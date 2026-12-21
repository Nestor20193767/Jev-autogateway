import json
import unicodedata
from pathlib import Path

FAQ_PATH = Path(__file__).parent / "faq_data.json"


def _normalize(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.lower())
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


def answer_faq(message: str) -> tuple[str, str]:
    """Deterministic zero-LLM-cost FAQ matcher."""
    faqs = json.loads(FAQ_PATH.read_text(encoding="utf-8"))
    norm_msg = _normalize(message)

    best_item = None
    best_score = 0
    for item in faqs:
        score = sum(1 for kw in item["keywords"] if _normalize(kw) in norm_msg)
        if score > best_score:
            best_score = score
            best_item = item

    if best_item is None:
        best_item = faqs[2]  # faq_about fallback

    return best_item["answer"], best_item["id"]
