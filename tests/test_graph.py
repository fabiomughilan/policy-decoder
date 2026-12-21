import json
from pathlib import Path
from policy_decoder.graph import Config, build_graph, decode
from policy_decoder.llm import ScriptedLLM, FakeLLM

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = str(ROOT / "data/samples/sample_health_policy.txt")
GOOD = json.loads((ROOT / "tests/golden/sample_health.fake.json").read_text(encoding="utf-8"))


def bad_copay():
    bad = dict(GOOD); bad["co_pay"] = {"value": "10%", "quote": "A co-payment of 10% applies.", "page": 2}; return bad


def test_repair_fixes_a_fabricated_quote():
    llm = ScriptedLLM([bad_copay(), {"co_pay": GOOD["co_pay"]}])
    findings = {f.field: f for f in decode(SAMPLE, llm)}
    assert findings["co_pay"].verified and "20%" in findings["co_pay"].value
    assert len(llm.prompts) == 2 and "co_pay" in llm.prompts[1] and "sum_insured" not in llm.prompts[1].split("POLICY TEXT")[0]


def test_repair_only_runs_when_needed():
    llm = ScriptedLLM([GOOD])
    decode(SAMPLE, llm)
    assert len(llm.prompts) == 1


def test_repair_is_bounded_and_failure_stays_flagged():
    llm = ScriptedLLM([bad_copay()])  # repair keeps returning the same bad answer
    findings = {f.field: f for f in decode(SAMPLE, llm, Config(max_repairs=2))}
    assert not findings["co_pay"].verified
    assert len(llm.prompts) == 3  # 1 extract + 2 repairs, then stop


def test_repair_can_correct_to_not_stated():
    llm = ScriptedLLM([bad_copay(), {"co_pay": {"value": None, "quote": None, "page": None}}])
    f = {x.field: x for x in decode(SAMPLE, llm)}["co_pay"]
    assert f.value is None


def test_rag_mode_sends_only_excerpts_and_still_verifies():
    llm = FakeLLM(GOOD)
    seen = []
    orig = llm.complete
    llm.complete = lambda p: (seen.append(p), orig(p))[1]
    findings = decode(SAMPLE, llm, Config(mode="rag", chunk_size=250, overlap=40, k=2))
    assert all(f.verified for f in findings)
    assert "Only excerpts are shown" in seen[0]
    full = decode(SAMPLE, FakeLLM(GOOD))  # full mode result is identical for a good model
    assert [f.value for f in full] == [f.value for f in findings]


def test_state_reports_repairs():
    llm = ScriptedLLM([bad_copay(), {"co_pay": GOOD["co_pay"]}])
    state = build_graph(llm).invoke({"path": SAMPLE})
    assert state["repairs"] == 1 and state["repaired_fields"] == ["co_pay"]
