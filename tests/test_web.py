import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from policy_decoder.web import app as webapp
from policy_decoder.llm import FakeLLM

ROOT = Path(__file__).resolve().parents[1]
client = TestClient(webapp.app)
SAMPLE = (ROOT / "data/samples/sample_health_policy.txt").read_bytes()
FAKE_A = json.loads((ROOT / "tests/golden/sample_health.fake.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("path", ["/", "/decode", "/compare", "/dashboard"])
def test_pages_render(path):
    r = client.get(path)
    assert r.status_code == 200 and "Policy Decoder" in r.text and "{{" not in r.text


def test_sample_decode_all_verified():
    d = client.get("/api/decode/sample").json()
    assert len(d["findings"]) == 10 and all(f["verified"] for f in d["findings"])
    assert d["findings"][0]["description"]


def test_sample_compare_has_differences():
    d = client.get("/api/compare/sample").json()
    st = {r["field"]: r["status"] for r in d["rows"]}
    assert st["waiting_pre_existing"] == "different" and st["room_rent_limit"] == "only_a"


def test_eval_replay_endpoint():
    d = client.get("/api/eval").json()
    assert d["mode"] == "replay" and d["hallucinated"] == 0 and d["policies"][0]["results"]


def test_upload_decode_with_fake_llm_and_cleanup(monkeypatch):
    monkeypatch.setattr(webapp, "make_llm", lambda key=None: FakeLLM(FAKE_A))
    r = client.post("/api/decode", files={"file": ("p.txt", SAMPLE, "text/plain")})
    assert r.status_code == 200 and r.json()["name"] == "p.txt"


def test_rejects_wrong_type():
    r = client.post("/api/decode", files={"file": ("x.exe", b"MZ", "application/octet-stream")})
    assert r.status_code == 415


def test_rejects_unreadable_document(monkeypatch):
    monkeypatch.setattr(webapp, "make_llm", lambda key=None: FakeLLM(FAKE_A))
    r = client.post("/api/decode", files={"file": ("p.txt", b"hi", "text/plain")})
    assert r.status_code == 422 and "error" in r.json()


def test_model_failure_is_reported_not_leaked(monkeypatch):
    class Boom:
        def complete(self, prompt): raise RuntimeError("secret internals tl-123")
    monkeypatch.setattr(webapp, "make_llm", lambda key=None: Boom())
    r = client.post("/api/decode", files={"file": ("p.txt", SAMPLE, "text/plain")})
    assert r.status_code == 502 and "tl-123" not in r.text


def test_findings_in_display_order():
    ids = [f["field"] for f in client.get("/api/decode/sample").json()["findings"]]
    assert ids[:3] == ["sum_insured", "premium", "waiting_initial"] and ids[-1] == "free_look"


@pytest.mark.parametrize("path", ["/static/theme.css", "/static/motion.js"])
def test_static_assets_served(path):
    assert client.get(path).status_code == 200


def test_pages_include_theme_and_reduced_motion_guard():
    for path in ["/", "/decode", "/compare", "/dashboard"]:
        assert "/static/theme.css" in client.get(path).text and "/static/motion.js" in client.get(path).text
    assert "prefers-reduced-motion" in client.get("/static/theme.css").text
