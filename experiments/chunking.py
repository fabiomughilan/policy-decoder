"""Chunk size x embedding model experiment: does retrieval put the right evidence in the top-k?
Metric: recall@k = share of (policy, field) pairs where one of the top-k chunks contains the gold evidence
(the expected value text, on the gold page). Gold comes from the golden set. Writes docs/CHUNKING_REPORT.md.
Usage: PYTHONPATH=src python experiments/chunking.py [--with-minilm]   (minilm downloads ~80 MB of model weights)"""
import json, sys, time
from pathlib import Path
from policy_decoder.ingest import load_pages
from policy_decoder.ontology import load_fields
from policy_decoder.retrieval import Retriever
from policy_decoder.verify import norm

ROOT = Path(__file__).resolve().parents[1]
SIZES = [200, 400, 800, 1600]
KS = [1, 3]


def gold_cases():
    for gf in sorted((ROOT / "tests/golden").glob("*.golden.json")):
        g = json.loads(gf.read_text(encoding="utf-8"))
        fake = json.loads(gf.with_name(gf.name.replace(".golden.json", ".fake.json")).read_text(encoding="utf-8"))
        for field, exp in g["expected"].items():
            if exp and fake.get(field, {}).get("page"):
                yield gf.name.split(".")[0], g["policy"], field, norm(exp), fake[field]["page"]


def evaluate(embedder: str, size: int):
    fields = {f["id"]: f for f in load_fields()}
    cases = list(gold_cases())
    hits = {k: 0 for k in KS}
    cache, t0, n_chunks = {}, time.time(), []
    for name, policy, field, exp, page in cases:
        if name not in cache:
            cache[name] = Retriever(load_pages(ROOT / policy), size=size, overlap=size // 5, embedder=embedder)
            n_chunks.append(len(cache[name].chunks))
        r = cache[name]
        top = r.for_fields([fields[field]], k=max(KS))[field]
        for k in KS:
            hits[k] += any(c.page == page and exp in norm(c.text) for c in top[:k])
    return {"embedder": embedder, "size": size, "cases": len(cases), "chunks/doc": round(sum(n_chunks) / len(n_chunks), 1),
            **{f"recall@{k}": round(hits[k] / len(cases), 3) for k in KS}, "secs": round(time.time() - t0, 1)}


def main():
    embedders = ["hash"] + (["minilm"] if "--with-minilm" in sys.argv else [])
    rows = []
    for e in embedders:
        for s in SIZES:
            rows.append(evaluate(e, s)); print(rows[-1])
    cols = ["embedder", "size", "chunks/doc", "recall@1", "recall@3", "secs"]
    md = ["# Chunking and embedding experiment", "",
          f"Golden cases: {rows[0]['cases']} (policy, field) pairs from {len(set(c[0] for c in gold_cases()))} policies "
          "(1 hand-written + synthetic). Synthetic policies share templates, so treat results as a method demo, not a benchmark.", "",
          "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    md += ["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in rows]
    if "--with-minilm" not in sys.argv:
        md += ["", "_Only the offline `hash` embedder was run. Re-run with `--with-minilm` for a real sentence-embedding comparison (downloads model weights)._"]
    (ROOT / "docs/CHUNKING_REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
