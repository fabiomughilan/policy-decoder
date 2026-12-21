"""Ask the LLM for ontology-driven fields, each with a verbatim quote and page number."""
import json, re
from dataclasses import dataclass, asdict
from .ingest import Page
from .llm import LLM
from .verify import quote_on_page

PROMPT = """You extract facts from an insurance policy document. Use ONLY the text below.
For each field, return the value as written plus a VERBATIM quote (copied exactly, max 300 chars) and its page number.
If the policy does not state a field, use null for value, quote and page. Never guess or use outside knowledge.

FIELDS:
{fields}

Return ONLY JSON: {{"<field_id>": {{"value": "...", "quote": "...", "page": <int>}}, ...}} with every field id present.

POLICY TEXT:
{policy}"""


@dataclass
class Finding:
    field: str
    label: str
    value: str | None
    quote: str | None
    page: int | None
    verified: bool


def build_prompt(pages: list[Page], fields: list[dict]) -> str:
    fl = "\n".join(f"- {f['id']}: {f['label']} - {f['description']}" for f in fields)
    pol = "\n\n".join(f"=== PAGE {p.num} ===\n{p.text}" for p in pages)
    return PROMPT.format(fields=fl, policy=pol)


def parse_json(text: str) -> dict:
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("No JSON found in model output")
    return json.loads(m.group(0))


def build_rag_prompt(context: str, fields: list[dict]) -> str:
    fl = "\n".join(f"- {f['id']}: {f['label']} - {f['description']}" for f in fields)
    return PROMPT.format(fields=fl, policy=context + "\n\n(Only excerpts are shown. If a field is not in the excerpts, use null.)")


def extract(pages: list[Page], fields: list[dict], llm: LLM, context: str | None = None) -> list[Finding]:
    """context=None sends the whole policy; otherwise only the retrieved excerpts (RAG mode)."""
    prompt = build_prompt(pages, fields) if context is None else build_rag_prompt(context, fields)
    data = parse_json(llm.complete(prompt))
    by_page = {p.num: p.text for p in pages}
    out = []
    for f in fields:
        d = data.get(f["id"]) or {}
        value, quote, page = d.get("value"), d.get("quote"), d.get("page")
        verified = bool(value) and page in by_page and quote_on_page(quote or "", by_page[page])
        out.append(Finding(f["id"], f["label"], value, quote, page, verified))
    return out


def to_dicts(findings: list[Finding]) -> list[dict]:
    return [asdict(f) for f in findings]
