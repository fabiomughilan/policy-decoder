"""LLM access behind a tiny interface so tests can swap in a deterministic fake."""
import json, os
from pathlib import Path
from typing import Protocol


def load_env(path: Path | None = None) -> None:
    """Load KEY=VALUE lines from the project's .env (git-ignored) without overriding real env vars."""
    path = path or Path(__file__).resolve().parents[2] / ".env"
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


class LLM(Protocol):
    def complete(self, prompt: str) -> str: ...


class AnthropicLLM:
    def __init__(self, model: str | None = None):
        import anthropic
        load_env()
        base, key = os.environ.get("LLM_BASE_URL"), os.environ.get("LLM_API_KEY")
        # Custom Anthropic-compatible endpoint if LLM_BASE_URL is set; otherwise the default Anthropic API.
        self.client = anthropic.Anthropic(base_url=base, api_key=key, timeout=120) if base else anthropic.Anthropic(timeout=120)
        self.model = model or os.environ.get("LLM_MODEL", "claude-opus-5-5")

    def complete(self, prompt: str) -> str:
        msg = self.client.messages.create(model=self.model, max_tokens=8000,
                                          messages=[{"role": "user", "content": prompt}])
        if msg.stop_reason == "refusal":
            raise RuntimeError("Model declined this request")
        return "".join(b.text for b in msg.content if b.type == "text")


class FakeLLM:
    """Returns a canned JSON answer; used in tests and CI (no network, no cost)."""
    def __init__(self, answer: dict | str):
        self.answer = answer if isinstance(answer, str) else json.dumps(answer)

    def complete(self, prompt: str) -> str:
        return self.answer


class ScriptedLLM:
    """Returns answers in order (the last one repeats). Records prompts. For testing multi-call flows."""
    def __init__(self, answers: list):
        self.answers = [a if isinstance(a, str) else json.dumps(a) for a in answers]
        self.prompts: list[str] = []

    def complete(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return self.answers[min(len(self.prompts) - 1, len(self.answers) - 1)]
