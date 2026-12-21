"""LLM access behind a tiny interface so tests can swap in a deterministic fake."""
import json
from typing import Protocol


class LLM(Protocol):
    def complete(self, prompt: str) -> str: ...


class AnthropicLLM:
    def __init__(self, model: str = "claude-opus-5-5"):
        import anthropic
        self.client = anthropic.Anthropic()  # ANTHROPIC_API_KEY from environment
        self.model = model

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
