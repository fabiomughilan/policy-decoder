"""Grounding check: every claimed quote must literally appear on the cited page."""
import re


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^\w%.,/ -]", " ", s.lower())).strip()


def quote_on_page(quote: str, page_text: str) -> bool:
    q = norm(quote)
    return bool(q) and q in norm(page_text)
