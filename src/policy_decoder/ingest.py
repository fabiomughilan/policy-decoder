"""Load a policy as a list of pages. Supports .pdf and .txt with '=== PAGE n ===' markers."""
import re
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Page:
    num: int
    text: str


def load_pages(path: str | Path) -> list[Page]:
    p = Path(path)
    if p.suffix.lower() == ".pdf":
        from pypdf import PdfReader
        return [Page(i + 1, (pg.extract_text() or "")) for i, pg in enumerate(PdfReader(str(p)).pages)]
    raw = p.read_text(encoding="utf-8")
    parts = re.split(r"^=== PAGE (\d+) ===\s*$", raw, flags=re.M)
    if len(parts) == 1:
        return [Page(1, raw)]
    return [Page(int(parts[i]), parts[i + 1].strip()) for i in range(1, len(parts), 2)]
