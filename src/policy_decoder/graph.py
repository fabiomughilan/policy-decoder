"""LangGraph pipeline: ingest -> extract -> verify -> report."""
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .ingest import load_pages
from .ontology import load_fields
from .extract import extract, Finding
from .llm import LLM


class State(TypedDict, total=False):
    path: str
    pages: list
    fields: list
    findings: list
    report: str


def build_graph(llm: LLM):
    def n_ingest(s: State):
        return {"pages": load_pages(s["path"]), "fields": load_fields()}

    def n_extract(s: State):
        return {"findings": extract(s["pages"], s["fields"], llm)}

    def n_report(s: State):
        return {"report": render(s["findings"])}

    g = StateGraph(State)
    g.add_node("ingest", n_ingest)
    g.add_node("extract", n_extract)   # extract() also verifies every quote against its page
    g.add_node("report", n_report)
    g.add_edge(START, "ingest")
    g.add_edge("ingest", "extract")
    g.add_edge("extract", "report")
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


def decode(path: str, llm: LLM) -> list[Finding]:
    return build_graph(llm).invoke({"path": path})["findings"]


def compare_policies(path_a: str, path_b: str, llm: LLM):
    from .compare import compare
    fa, fb = decode(path_a, llm), decode(path_b, llm)
    return compare(fa, fb, load_fields())
