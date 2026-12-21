import argparse, sys
from pathlib import Path
from .graph import build_graph, compare_policies
from .compare import render_comparison
from .llm import AnthropicLLM


def main(argv=None):
    ap = argparse.ArgumentParser(description="Decode one insurance policy, or compare two")
    ap.add_argument("policies", nargs="+", help="one or two .pdf/.txt policy files")
    a = ap.parse_args(argv)
    if len(a.policies) > 2:
        ap.error("give one policy to decode or two to compare")
    sys.stdout.reconfigure(encoding="utf-8")
    llm = AnthropicLLM()
    if len(a.policies) == 1:
        print(build_graph(llm).invoke({"path": a.policies[0]})["report"])
    else:
        rows = compare_policies(a.policies[0], a.policies[1], llm)
        print(render_comparison(rows, Path(a.policies[0]).stem, Path(a.policies[1]).stem))


if __name__ == "__main__":
    main()
