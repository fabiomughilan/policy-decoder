import asyncio, json
from pathlib import Path
import pytest
from policy_decoder import mcp_server as m
from policy_decoder.llm import FakeLLM
from policy_decoder.retry import with_retries
from mcp.server.mcpserver.exceptions import ToolError

ROOT = Path(__file__).resolve().parents[1]
FAKE_A = json.loads((ROOT / "tests/golden/sample_health.fake.json").read_text(encoding="utf-8"))
FAKE_B = json.loads((ROOT / "tests/golden/sample_health_b.fake.json").read_text(encoding="utf-8"))


class Flaky:
    def __init__(self, fails, exc): self.n, self.fails, self.exc = 0, fails, exc
    def __call__(self):
        self.n += 1
        if self.n <= self.fails: raise self.exc
        return "ok"


def test_retry_succeeds_after_transient_failures():
    f, waits = Flaky(2, ConnectionError("x")), []
    assert with_retries(f, attempts=3, base_delay=1, retry_on=(ConnectionError,), sleep=waits.append) == "ok"
    assert f.n == 3 and waits == [1, 2]  # exponential backoff


def test_retry_gives_up_and_raises():
    f = Flaky(5, ConnectionError("x"))
    with pytest.raises(ConnectionError):
        with_retries(f, attempts=3, retry_on=(ConnectionError,), sleep=lambda s: None)
    assert f.n == 3


def test_non_transient_error_is_not_retried():
    f = Flaky(5, ValueError("bad"))
    with pytest.raises(ValueError):
        with_retries(f, attempts=3, retry_on=(ConnectionError,), sleep=lambda s: None)
    assert f.n == 1


def test_path_guard(monkeypatch, tmp_path):
    monkeypatch.setenv("POLICY_DIR", str(ROOT / "data"))
    assert m.safe_path("samples/sample_health_policy.txt").name == "sample_health_policy.txt"
    for bad in ["../README.md", "../../Windows/win.ini", str(tmp_path / "x.txt"), "samples/missing.txt", "samples"]:
        with pytest.raises(ToolError):
            m.safe_path(bad)


def test_rejects_wrong_extension(monkeypatch, tmp_path):
    monkeypatch.setenv("POLICY_DIR", str(tmp_path))
    (tmp_path / "x.exe").write_bytes(b"MZ")
    with pytest.raises(ToolError):
        m.safe_path("x.exe")


def call(name, args):
    return asyncio.run(m.server.call_tool(name, args))


def test_tools_are_listed():
    assert {t.name for t in asyncio.run(m.server.list_tools())} == {"list_fields", "decode_policy", "compare_policies"}


def test_decode_tool_returns_cited_findings(monkeypatch):
    monkeypatch.setenv("POLICY_DIR", str(ROOT / "data"))
    monkeypatch.setattr(m, "make_llm", lambda: FakeLLM(FAKE_A))
    res = call("decode_policy", {"path": "samples/sample_health_policy.txt"})
    data = json.loads(res.content[0].text)
    assert len(data["findings"]) == 10 and all(f["verified"] for f in data["findings"])


def test_tool_error_is_clean_for_outside_path(monkeypatch):
    monkeypatch.setenv("POLICY_DIR", str(ROOT / "data"))
    with pytest.raises(ToolError, match="outside the allowed folder"):
        call("decode_policy", {"path": "../README.md"})
