import json
from pathlib import Path
from policy_decoder.ontology import load_fields
from policy_decoder.ingest import load_pages
from policy_decoder.verify import quote_on_page
from policy_decoder.extract import extract, parse_json
from policy_decoder.llm import FakeLLM
from policy_decoder.graph import decode, render
from policy_decoder import eval as ev

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "data/samples/sample_health_policy.txt"
FAKE = json.loads((ROOT / "tests/golden/sample_health.fake.json").read_text(encoding="utf-8"))


def test_ontology_has_core_fields():
    ids = {f["id"] for f in load_fields()}
    assert {"sum_insured", "co_pay", "exclusions", "waiting_pre_existing"} <= ids


def test_pages_split():
    pages = load_pages(SAMPLE)
    assert [p.num for p in pages] == [1, 2, 3, 4]


def test_verify_whitespace_and_case_tolerant():
    assert quote_on_page("co-payment  of 20%", "A Co-payment of 20% applies")
    assert not quote_on_page("co-payment of 30%", "A co-payment of 20% applies")


def test_parse_json_with_chatter():
    assert parse_json('Here you go: {"a": 1} thanks') == {"a": 1}


def test_all_fields_verified_with_good_answer():
    findings = decode(str(SAMPLE), FakeLLM(FAKE))
    assert all(f.verified for f in findings)


def test_fabricated_quote_is_flagged():
    bad = dict(FAKE)
    bad["co_pay"] = {"value": "10%", "quote": "A co-payment of 10% applies to all claims.", "page": 2}
    findings = {f.field: f for f in decode(str(SAMPLE), FakeLLM(bad))}
    assert not findings["co_pay"].verified
    assert "UNVERIFIED" in render(list(findings.values()))


def test_wrong_page_is_flagged():
    bad = dict(FAKE)
    bad["premium"] = {**FAKE["premium"], "page": 3}
    findings = {f.field: f for f in decode(str(SAMPLE), FakeLLM(bad))}
    assert not findings["premium"].verified


def test_missing_field_reported_not_invented():
    partial = {k: v for k, v in FAKE.items() if k != "free_look"}
    findings = {f.field: f for f in decode(str(SAMPLE), FakeLLM(partial))}
    assert findings["free_look"].value is None
    assert "not stated" in render(list(findings.values()))


def test_golden_eval_plumbing():
    res = ev.run(ev.fake_for)
    assert res["accuracy"] == 1.0 and res["hallucinated"] == 0
