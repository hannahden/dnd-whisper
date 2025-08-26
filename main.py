import argparse, os, time
from tqdm.auto import tqdm
from chunker import chunk_text_with_overlap
from llm_client import call_llm_draft_from_chunk, call_llm_merge_final
from utils import read_transcript, save_markdown, extract_markdown_only

def parse_args():
    ap = argparse.ArgumentParser(description="DnD Session Note: транскрипт → Markdown (через чанки)")
    ap.add_argument("--transcript", required=True, help="Путь к .txt с транскриптом")
    ap.add_argument("--out-final", default="session_note.md", help="Куда сохранить финальную заметку")
    ap.add_argument("--out-drafts", default="drafts.md", help="Куда писать промежуточные черновики")
    ap.add_argument("--campaign", default="—", help="Frontmatter: campaign")
    ap.add_argument("--session",  default="—", help="Frontmatter: session")
    ap.add_argument("--date",     default="—", help="Frontmatter: date (YYYY-MM-DD) или —")
    ap.add_argument("--chunk-size", type=int, default=20000, help="Размер чанка (символов)")
    ap.add_argument("--overlap",     type=int, default=120, help="Перекрытие между чанками (символов)")
    ap.add_argument("--sleep-secs",  type=float, default=0.0, help="Пауза между вызовами (сек) для лимитов")
    return ap.parse_args()

def main():
    args = parse_args()

    text = read_transcript(args.transcript)
    chs = chunk_text_with_overlap(text, max_chars=args.chunk_size, overlap=args.overlap)
    print(f"• Чанков: {len(chs)}")

    drafts = []
    with tqdm(total=len(chs), desc="Chunks → drafts", unit="chunk") as pbar:
        for chunk in chs:
            draft = call_llm_draft_from_chunk(chunk)
            drafts.append(draft)

            # перезаписываем черновики (удобно на случай падений)
            with open(args.out_drafts, "w", encoding="utf-8") as f:
                f.write("\n\n---\n\n".join(drafts))

            pbar.update(1)
            pbar.set_postfix(draft_len=len(draft))
            if args.sleep_secs > 0:
                time.sleep(args.sleep_secs)

    drafts_md = "\n\n---\n\n".join(drafts)
    final_md_raw = call_llm_merge_final(
        drafts_md,
        campaign=args.campaign,
        session=args.session,
        date=args.date,
    )
    final_md = extract_markdown_only(final_md_raw)
    save_markdown(final_md, args.out_final)
    print(f"✓ Готово: {args.out_final}")

if __name__ == "__main__":
    main()