import re
from typing import List

_SENT_SPLIT = re.compile(r"(?<=[.!?…])\s+")
_WS_SPLIT   = re.compile(r"\s+")

def _normalize(text: str) -> str:
    text = (text or "").replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)
    return text.strip()

def _split_words_to_max(text: str, max_len: int) -> List[str]:
    parts: List[str] = []
    cur = ""
    for w in _WS_SPLIT.split(text):
        if not w:
            continue
        if len(w) > max_len:
            if cur:
                parts.append(cur); cur = ""
            for i in range(0, len(w), max_len):
                parts.append(w[i:i+max_len])
            continue
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= max_len:
            cur += " " + w
        else:
            parts.append(cur); cur = w
    if cur:
        parts.append(cur)
    return parts

def _split_to_max(text: str, max_len: int) -> List[str]:
    if len(text) <= max_len:
        return [text]
    out: List[str] = []
    sents = [s.strip() for s in _SENT_SPLIT.split(text) if s.strip()]
    buf = ""
    for s in sents:
        if not buf:
            if len(s) <= max_len:
                buf = s
            else:
                out.extend(_split_words_to_max(s, max_len))
        else:
            candidate = f"{buf} {s}"
            if len(candidate) <= max_len:
                buf = candidate
            else:
                out.append(buf)
                if len(s) <= max_len:
                    buf = s
                else:
                    out.extend(_split_words_to_max(s, max_len))
                    buf = ""
    if buf:
        out.append(buf)
    return out

def chunk_text_with_overlap(text: str, max_chars: int = 9000, overlap: int = 400) -> List[str]:
    """
    Делит текст на чанки длиной ≤ max_chars с перекрытием overlap.
    Режет по абзацам; при необходимости — по предложениям/словам. Гарантирует, что ни один чанк не длиннее max_chars.
    """
    if max_chars <= 0:
        raise ValueError("max_chars must be > 0")
    if overlap < 0 or overlap >= max_chars:
        raise ValueError("overlap must be in [0, max_chars-1]")

    text = _normalize(text)
    if not text:
        return []

    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: List[str] = []
    cur = ""

    def push_chunk():
        nonlocal cur
        if cur.strip():
            chunks.append(cur.strip())
        cur = ""

    def start_new_chunk_with_overlap():
        nonlocal cur
        tail = chunks[-1][-overlap:] if (overlap > 0 and chunks) else ""
        cur = tail

    for p in paragraphs:
        blocks = _split_to_max(p, max_chars)
        for block in blocks:
            sep = "\n\n" if cur else ""
            if len(cur) + len(sep) + len(block) <= max_chars:
                cur = f"{cur}{sep}{block}" if cur else block
            else:
                push_chunk()
                start_new_chunk_with_overlap()
                while block:
                    avail = max_chars - len(cur) - (2 if cur else 0)
                    if avail <= 0:
                        push_chunk()
                        start_new_chunk_with_overlap()
                        avail = max_chars - len(cur) - (2 if cur else 0)
                    if len(block) <= avail:
                        cur = f"{cur}\n\n{block}" if cur else block
                        block = ""
                    else:
                        subparts = _split_to_max(block, avail) if avail > 8 else [block[:avail]]
                        head = subparts[0].strip()
                        cur = f"{cur}\n\n{head}" if cur else head
                        block = block[len(head):].lstrip()

    if cur.strip():
        push_chunk()

    assert all(len(c) <= max_chars for c in chunks), "Internal error: chunk too long"
    return chunks