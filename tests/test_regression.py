from policy_decoder.regression import diff, cause, to_markdown


def run(results, name="p"):
    return {"accuracy": 1.0, "groundedness": 1.0, "hallucinated": 0,
            "policies": [{"name": name, "policy_path": "data/samples/sample_health_policy.txt", "results": results}]}


def r(field, value, ok=True, verified=True, expected="x"):
    return dict(field=field, label=field, expected=expected, value=value, ok=ok, verified=verified)


def test_detects_wrong_value_as_agent_cause():
    d = diff(run([r("a", "5")]), run([r("a", "6", ok=False)]))
    assert d["summary"]["regressed"] == 1 and d["changes"][0]["cause"] == "agent"


def test_fabricated_quote_with_right_value_is_a_grounding_regression():
    d = diff(run([r("a", "5")]), run([r("a", "5", ok=True, verified=False)]))
    assert d["changes"][0]["cause"] == "grounding"


def test_expected_value_absent_from_document_is_a_data_cause():
    assert cause(r("a", "5", ok=False, expected="zzz-not-in-doc"), "some document text") == "data"


def test_fixed_and_unchanged_are_counted():
    d = diff(run([r("a", "1", ok=False), r("b", "2", ok=False)]), run([r("a", "1"), r("b", "9", ok=False)]))
    assert d["summary"]["fixed"] == 1 and d["summary"]["unchanged_failing"] == 1 and d["summary"]["regressed"] == 0


def test_markdown_renders():
    d = diff(run([r("a", "5")]), run([r("a", "6", ok=False)]))
    assert "| p | a | regressed | agent |" in to_markdown(d, "old", "new")
