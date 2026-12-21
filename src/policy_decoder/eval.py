"""Golden-set evaluation. `python -m policy_decoder.eval --live` runs the real model.
Metrics: value accuracy, groundedness (verified / stated), hallucinations (stated but unverified)."""
import json, sys
from pathlib import Path
from .graph import decode
from .llm import AnthropicLLM, FakeLLM
from .verify import norm

GOLDEN = Path(__file__).resolve().parents[2] / "tests" / "golden"
ROOT = Path(__file__).resolve().parents[2]


def run(llm_for=None, cfg=None):
    totals = dict(fields=0, correct=0, stated=0, verified=0, hallucinated=0)
    policies = []
    for gf in sorted(GOLDEN.glob("*.golden.json")):
        pol = dict(name=gf.name.replace(".golden.json", ""), fields=0, correct=0, verified=0, hallucinated=0, results=[])
        g = json.loads(gf.read_text(encoding="utf-8"))
        llm = llm_for(gf) if llm_for else AnthropicLLM()
        for f in decode(str(ROOT / g["policy"]), llm, cfg):
            exp = g["expected"].get(f.field)
            ok = bool((exp is None and f.value is None) or (exp is not None and f.value and norm(exp) in norm(f.value)))
            totals["fields"] += 1
            pol["fields"] += 1
            if f.value is not None:
                totals["stated"] += 1
                totals["verified"] += f.verified
                totals["hallucinated"] += (not f.verified)
                pol["verified"] += f.verified
                pol["hallucinated"] += (not f.verified)
            totals["correct"] += ok
            pol["correct"] += ok
            pol["results"].append(dict(field=f.field, label=f.label, expected=exp, value=f.value, quote=f.quote, page=f.page, ok=ok, verified=f.verified))
        pol["policy_path"] = g["policy"]
        policies.append(pol)
    t = totals
    return {**t, "accuracy": t["correct"] / max(t["fields"], 1), "groundedness": t["verified"] / max(t["stated"], 1), "policies": policies}


def fake_for(gf: Path):
    return FakeLLM(json.loads(gf.with_name(gf.name.replace(".golden.json", ".fake.json")).read_text(encoding="utf-8")))


if __name__ == "__main__":
    res = run() if "--live" in sys.argv else run(fake_for)
    brief = {k: v for k, v in res.items() if k != "policies"}
    print(json.dumps(brief, indent=2))
    for p in res["policies"]:
        print(f"  {p['name']:<14} correct {p['correct']}/{p['fields']}  verified {p['verified']}  hallucinated {p['hallucinated']}")
    sys.exit(0 if res["accuracy"] >= 0.8 and res["hallucinated"] == 0 else 1)
