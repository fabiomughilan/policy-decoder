"""Compare two eval runs (e.g. before/after a model or prompt change) field by field and label each new failure's cause.

Causes (where to look first):
  data       the expected value is not in the document at all -> the golden label or document is wrong
  grounding  the model stated a value but its quote is not on the cited page -> fabricated or misquoted evidence
  agent      the quote is real but the value is wrong, a stated field is missing, or something was over-extracted
"""
from pathlib import Path
from .verify import norm

ROOT = Path(__file__).resolve().parents[2]


def doc_text(policy_path: str) -> str:
    return norm((ROOT / policy_path).read_text(encoding="utf-8"))


def cause(r: dict, doc: str) -> str:
    if r["expected"] is not None and norm(r["expected"]) not in doc:
        return "data"
    if r["value"] is not None and not r["verified"]:
        return "grounding"
    return "agent"


def diff(base: dict, cand: dict) -> dict:
    """base/cand are eval.run() results. Returns per-field changes plus a summary."""
    bmap = {p["name"]: {r["field"]: r for r in p["results"]} for p in base["policies"]}
    changes, summary = [], dict(regressed=0, fixed=0, unchanged_failing=0, by_cause={})
    for p in cand["policies"]:
        doc = doc_text(p["policy_path"])
        for r in p["results"]:
            b = bmap.get(p["name"], {}).get(r["field"])
            if b is None:
                continue
            lost_proof = r["value"] is not None and not r["verified"] and (b["value"] is None or b["verified"])
            if b["ok"] and (not r["ok"] or lost_proof):  # wrong value, OR right value whose evidence is no longer provable
                c = cause(r, doc)
                summary["regressed"] += 1
                summary["by_cause"][c] = summary["by_cause"].get(c, 0) + 1
                changes.append(dict(kind="regressed", cause=c, policy=p["name"], field=r["field"], expected=r["expected"], before=b["value"], after=r["value"], verified=r["verified"]))
            elif not b["ok"] and r["ok"]:
                summary["fixed"] += 1
                changes.append(dict(kind="fixed", cause="", policy=p["name"], field=r["field"], expected=r["expected"], before=b["value"], after=r["value"], verified=r["verified"]))
            elif not b["ok"] and not r["ok"]:
                summary["unchanged_failing"] += 1
    return {"summary": summary, "changes": changes,
            "metrics": {k: {"before": round(base[k], 3), "after": round(cand[k], 3)} for k in ("accuracy", "groundedness")} | {"hallucinated": {"before": base["hallucinated"], "after": cand["hallucinated"]}}}


def to_markdown(d: dict, base_name: str, cand_name: str) -> str:
    m, s = d["metrics"], d["summary"]
    out = [f"# Regression report: {base_name} -> {cand_name}", "",
           "| metric | before | after |", "|---|---|---|",
           *[f"| {k} | {v['before']} | {v['after']} |" for k, v in m.items()], "",
           f"Regressed fields: **{s['regressed']}**, fixed: **{s['fixed']}**, still failing: {s['unchanged_failing']}.",
           "Causes of regressions: " + (", ".join(f"{k}={v}" for k, v in sorted(s["by_cause"].items())) or "none"), ""]
    if d["changes"]:
        out += ["| policy | field | change | cause | expected | before | after |", "|---|---|---|---|---|---|---|"]
        for c in d["changes"]:
            out.append(f"| {c['policy']} | {c['field']} | {c['kind']} | {c['cause']} | {c['expected']} | {c['before']} | {c['after']} |")
    out += ["", "_Cause guide: data = label/document problem; grounding = quote not on cited page; agent = wrong or missing value with a real quote._"]
    return "\n".join(out) + "\n"
