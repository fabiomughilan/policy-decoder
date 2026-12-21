import json
from pathlib import Path
from policy_decoder.compare import compare, render_comparison, parse_amount, parse_days, parse_percent
from policy_decoder.graph import decode
from policy_decoder.llm import FakeLLM
from policy_decoder.ontology import load_fields

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "data/samples/sample_health_policy.txt"
B = ROOT / "data/samples/sample_health_policy_b.txt"
fa = json.loads((ROOT / "tests/golden/sample_health.fake.json").read_text(encoding="utf-8"))
fb = json.loads((ROOT / "tests/golden/sample_health_b.fake.json").read_text(encoding="utf-8"))


def rows(a=fa, b=fb):
    return {r.field: r for r in compare(decode(str(A), FakeLLM(a)), decode(str(B), FakeLLM(b)), load_fields())}


def test_parsers():
    assert parse_amount("Rs. 5,00,000 per policy year") == 500000
    assert parse_days("36 months") == 1080 and parse_days("15 days") == 15
    assert parse_percent("20% for insured aged 61+") == 20


def test_numeric_differences_and_same():
    r = rows()
    assert r["waiting_initial"].status == "same"
    assert r["waiting_pre_existing"].status == "different" and "B is lower" in r["waiting_pre_existing"].note
    assert r["sum_insured"].status == "different" and "B is higher" in r["sum_insured"].note


def test_only_in_one_policy():
    r = rows()
    assert r["room_rent_limit"].status == "only_a"
    assert r["sub_limits"].status == "only_a"


def test_unverified_value_excluded_from_numeric_verdict():
    bad = dict(fb)
    bad["co_pay"] = {"value": "0%", "quote": "There is no co-payment.", "page": 2}
    r = rows(b=bad)
    assert r["co_pay"].status == "unverified"


def test_render_has_citations_and_disclaimer():
    text = render_comparison(list(rows().values()), "A", "B")
    assert "not insurance advice" in text and "p.2" in text and "[different]" in text
