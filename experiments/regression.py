"""Model/prompt regression report.
  python experiments/regression.py            -> DEMO: replays recorded answers as the 'before' model and a deliberately
                                                 degraded copy as the 'after' model (shows the report format; not a real model).
  python experiments/regression.py --live-model other-model-name
                                              -> runs the golden set on LLM_MODEL (before) and the named model (after). Costs API credits.
Writes docs/REGRESSION_REPORT.md."""
import json, os, random, sys
from pathlib import Path
from policy_decoder.eval import run, fake_for
from policy_decoder.llm import FakeLLM, AnthropicLLM, load_env
from policy_decoder.regression import diff, to_markdown

ROOT = Path(__file__).resolve().parents[1]


def degraded_for(gf: Path, seed: int = 7):
    """Simulated 'bad model update': misreads some numbers, fabricates some quotes, misses some fields."""
    rng = random.Random(seed + len(gf.name))
    ans = json.loads(gf.with_name(gf.name.replace(".golden.json", ".fake.json")).read_text(encoding="utf-8"))
    for k, v in ans.items():
        if v["value"] is None or rng.random() > 0.18:
            continue
        mode = rng.choice(["misread", "fabricate", "miss"])
        if mode == "misread":
            v["value"] = "".join(str((int(ch) + 1) % 10) if ch.isdigit() else ch for ch in v["value"])
        elif mode == "fabricate":
            v["quote"] = "As stated in the policy schedule, this applies as described."
        else:
            v.update(value=None, quote=None, page=None)
    return FakeLLM(ans)


def main():
    if "--live-model" in sys.argv:
        load_env()
        other = sys.argv[sys.argv.index("--live-model") + 1]
        before_name = os.environ.get("LLM_MODEL", "baseline")
        base = run(lambda gf: AnthropicLLM(model=before_name)); cand = run(lambda gf: AnthropicLLM(model=other)); cand_name = other
    else:
        before_name, cand_name = "recorded-baseline", "simulated-degraded"
        base = run(fake_for); cand = run(degraded_for)
    d = diff(base, cand)
    md = to_markdown(d, before_name, cand_name)
    if cand_name == "simulated-degraded":
        md = md.replace("\n", "\n> DEMO: the 'after' run is a simulated degraded model, to show the report format. Not a real model comparison.\n", 1)
    (ROOT / "docs/REGRESSION_REPORT.md").write_text(md, encoding="utf-8")
    print(md[:1800])


if __name__ == "__main__":
    main()
