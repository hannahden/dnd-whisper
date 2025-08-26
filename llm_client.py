import os, time
from openai import OpenAI
from prompts import SYSTEM_DRAFT, USER_DRAFT_TEMPLATE, SYSTEM_MERGE, USER_MERGE_TEMPLATE

MODEL = os.getenv("LLM_MODEL", "gpt-5")
API_KEY = os.getenv("OPENAI_API_KEY")

if not API_KEY:
    raise RuntimeError("OPENAI_API_KEY не найден. Установи переменную окружения или .env.")

client = OpenAI(api_key=API_KEY)

def call_llm_draft_from_chunk(fragment: str, *, temperature: float = 0.1) -> str:
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_DRAFT},
            {"role": "user", "content": USER_DRAFT_TEMPLATE.format(fragment=fragment)}
        ],
    )
    return (resp.choices[0].message.content or "").strip()

def call_llm_merge_final(
    drafts_md: str,
    campaign: str = "—",
    session: str = "—",
    date: str = "—",
    *,
    max_retries: int = 3,
    backoff_base: float = 2.0,
) -> str:
    user_msg = USER_MERGE_TEMPLATE.format(
        drafts_md=drafts_md,
        campaign=campaign,
        session=session,
        date=date,
    )
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model=MODEL,
                messages=[
                    {"role": "system", "content": SYSTEM_MERGE},
                    {"role": "user", "content": user_msg},
                ],
            )
            return (resp.choices[0].message.content or "").strip()
        except Exception as e:
            last_err = e
            if attempt == max_retries:
                raise
            time.sleep(backoff_base ** attempt)
    raise last_err