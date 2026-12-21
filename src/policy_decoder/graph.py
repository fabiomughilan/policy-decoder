"""LangGraph pipeline:  ingest -> [retrieve] -> extract -> check --(unverified facts)--> repair -> check -> report.

The check/repair loop re-asks the model ONLY about facts whose quote could not be found on the cited page,
at most `max_repairs` times. Anything still unproven stays flagged UNVERIFIED (it is never silently accepted)."""
from dataclasses import dataclass
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .ingest import load_pages
from .ontology import load_fields
from .extract import extract, Finding, parse_json
from .verify import quote_on_page
from .llm import LLM


@dataclass
class Config:
    mode: str = "full"          # "full" = whole policy in the prompt, "rag" = retrieved excerpts only
    chunk_size: int = 600
    overlap: int = 100
    embedder: str = "hash"
    k: int = 3
    max_repairs: int = 1


class State(TypedDict, total=False):
    path: str
    pages: list
    fields: list
    retriever: object
    context: str
    findings: list
    repairs: int
    repaired_fields: list
    report: str


REPAIR_PROMPT = """Some facts you extracted earlier could not be verified: the quote you gave was not found on the page you cited.
Re-read the policy text below. For each field, return a corrected value with a VERBATIM quote copied exactly and its page number,
or null for value, quote and page if the policy does not state it. Never guess.

FIELDS TO FIX:
{fields}

Return ONLY JSON: {{"<field_id>": {{"value": "...", "quote": "...", "page": <int>}}, ...}}

POLICY TEXT:
{policy}"""


def bad_fields(findings: list[Finding]) -> list[Finding]:
    return [f for f in findings if f.value is not None and not f.verified]


def build_graph(llm: LLM, cfg: Config | None = None):
    cfg = cfg or Config()

    def n_ingest(s: State):
        return {"pages": load_pages(s["path"]), "fields": load_fields(), "repairs": 0, "repaired_fields": []}

    def n_retrieve(s: State):
        from .retrieval import Retriever, context_text
        r = Retriever(s["pages"], cfg.chunk_size, cfg.overlap, cfg.embedder)
        return {"retriever": r, "context": context_text(r.for_fields(s["fields"], cfg.k))}

    def n_extract(s: State):
        return {"findings": extract(s["pages"], s["fields"], llm, context=s.get("context"))}

    def route(s: State):
        return "repair" if bad_fields(s["findings"]) and s["repairs"] < cfg.max_repairs else "report"

    def n_repair(s: State):
        bad = bad_fields(s["findings"])
        ids = {f.field for f in bad}
        fields = [f for f in s["fields"] if f["id"] in ids]
        if cfg.mode == "rag":  # widen retrieval for just these fields
            from .retrieval import context_text
            policy = context_text(s["retriever"].for_fields(fields, cfg.k * 2))
        else:
            policy = "\n\n".join(f"=== PAGE {p.num} ===\n{p.text}" for p in s["pages"])
        fl = "\n".join(f"- {f['id']}: {f['label']} (previous quote: {next(b.quote for b in bad if b.field == f['id'])!r})" for f in fields)
        try:
            data = parse_json(llm.complete(REPAIR_PROMPT.format(fields=fl, policy=policy)))
        except Exception:
            data = {}
        by_page = {p.num: p.text for p in s["pages"]}
        out = []
        for f in s["findings"]:
            d = data.get(f.field) if f.field in ids else None
            if isinstance(d, dict):
                v, q, pg = d.get("value"), d.get("quote"), d.get("page")
                ok = bool(v) and pg in by_page and quote_on_page(q or "", by_page[pg])
                f = Finding(f.field, f.label, v, q, pg, ok)
            out.append(f)
        return {"findings": out, "repairs": s["repairs"] + 1, "repaired_fields": sorted(set(s["repaired_fields"]) | ids)}

    def n_report(s: State):
        return {"report": render(s["findings"])}

    g = StateGraph(State)
    g.add_node("ingest", n_ingest)
    g.add_node("extract", n_extract)   # extract() verifies every quote against its page
    g.add_node("repair", n_repair)
    g.add_node("report", n_report)
    g.add_edge(START, "ingest")
    if cfg.mode == "rag":
        g.add_node("retrieve", n_retrieve)
        g.add_edge("ingest", "retrieve")
        g.add_edge("retrieve", "extract")
    else:
        g.add_edge("ingest", "extract")
    g.add_conditional_edges("extract", route, {"repair": "repair", "report": "report"})
    g.add_conditional_edges("repair", route, {"repair": "repair", "report": "report"})
    g.add_edge("report", END)
    return g.compile()


def render(findings: list[Finding]) -> str:
    lines = ["# Policy card (educational, not insurance advice)\n"]
    for f in findings:
        if f.value is None:
            lines.append(f"- **{f.label}:** not stated in the document")
        elif f.verified:
            lines.append(f"- **{f.label}:** {f.value}  _(p.{f.page}: \"{f.quote}\")_")
        else:
            lines.append(f"- **{f.label}:** UNVERIFIED - the model's quote was not found on the cited page. Check manually.")
    return "\n".join(lines)


def decode(path: str, llm: LLM, cfg: Config | None = None) -> list[Finding]:
    return build_graph(llm, cfg).invoke({"path": path})["findings"]


def compare_policies(path_a: str, path_b: str, llm: LLM, cfg: Config | None = None):
    from .compare import compare
    return compare(decode(path_a, llm, cfg), decode(path_b, llm, cfg), load_fields())
