import re
from pathlib import Path

def read_transcript(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

def save_markdown(md: str, out_path: str) -> None:
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    if not md.endswith("\n"):
        md += "\n"
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(md)

def extract_markdown_only(s: str) -> str:
    m = re.search(r'(?m)^---\s*$', s)
    return s[m.start():].lstrip() if m else s.strip()