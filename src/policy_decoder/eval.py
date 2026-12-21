"""Golden-set evaluation. `python -m policy_decoder.eval --live` runs the real model.
Metrics: value accuracy, groundedness (verified / stated), hallucinations (stated but unverified)."""
import json, sys
from pathlib import Path
from .graph import decode
from .llm import AnthropicLLM, FakeLLM
from .verify import norm

GOLDEN = Path(__file__).resolve().parents[2] / "tests" / "golden"
ROOT = Path(__file__).resolve().parents[2]


def run(llm_for=None):
    totals = dict(fields=0, correct=0, stated=0, verified=0, hallucinated=0)
    for gf in sorted(GOLDEN.glob("*.golden.json")):
        g = json.loads(gf.read_text(encoding="utf-8"))
        llm = llm_for(gf) if llm_for else AnthropicLLM()
        for f in decode(str(ROOT / g["policy"]), llm):
            exp = g["expected"].get(f.field)
            totals["fields"] += 1
            if f.value is not None:
                totals["stated"] += 1
                totals["verified"] += f.verified
                totals["hallucinated"] += (not f.verified)
            if (exp is None and f.value is None) or (exp is not None and f.value and norm(exp) in norm(f.value)):
                totals["correct"] += 1
    t = totals
    return {**t, "accuracy": t["correct"] / max(t["fields"], 1), "groundedness": t["verified"] / max(t["stated"], 1)}


def fake_for(gf: Path):
    return FakeLLM(json.loads(gf.with_name(gf.name.replace(".golden.json", ".fake.json")).read_text(encoding="utf-8")))


if __name__ == "__main__":
    res = run() if "--live" in sys.argv else run(fake_for)
    print(json.dumps(res, indent=2))
    sys.exit(0 if res["accuracy"] >= 0.8 and res["hallucinated"] == 0 else 1)
