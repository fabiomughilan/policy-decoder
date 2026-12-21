"""MCP server exposing the Policy Decoder as tools for any MCP client (agents, IDEs).

Safety: file access is limited to POLICY_DIR (default: ./data); only .pdf/.txt up to 20 MB; transient model
errors are retried with backoff; every failure becomes a clear tool error, never a stack trace or a secret.
Run (stdio):  PYTHONPATH=src python -m policy_decoder.mcp_server
"""
import os
from dataclasses import asdict
from pathlib import Path

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from .compare import compare
from .graph import decode
from .llm import AnthropicLLM, load_env
from .ontology import load_fields
from .retry import with_retries

ROOT = Path(__file__).resolve().parents[2]
MAX_BYTES = 20 * 1024 * 1024
ALLOWED_SUFFIX = {".pdf", ".txt"}

server = MCPServer("policy-decoder", instructions="Decode and compare insurance policies. Every fact carries a verbatim quote and page; "
                   "unverifiable claims are flagged. Educational only, not insurance advice.")


def make_llm():  # patched in tests
    load_env()
    return AnthropicLLM()


def safe_path(raw: str) -> Path:
    base = Path(os.environ.get("POLICY_DIR", ROOT / "data")).resolve()
    p = Path(raw)
    p = (p if p.is_absolute() else base / p).resolve()
    if base != p and base not in p.parents:
        raise ToolError(f"Path is outside the allowed folder ({base.name}).")
    if p.suffix.lower() not in ALLOWED_SUFFIX:
        raise ToolError("Only .pdf and .txt files are supported.")
    if not p.is_file():
        raise ToolError("File not found.")
    if p.stat().st_size > MAX_BYTES:
        raise ToolError("File is larger than 20 MB.")
    return p


def _decode(path: str, llm=None) -> list:
    p = safe_path(path)
    llm = llm or make_llm()
    try:
        return with_retries(lambda: decode(str(p), llm))
    except ToolError:
        raise
    except Exception as e:
        raise ToolError(f"Decoding failed after retries ({type(e).__name__}).") from None


@server.tool()
def list_fields() -> list[dict]:
    """List the policy fields the decoder extracts (from the insurance ontology)."""
    return [{k: f[k] for k in ("id", "label", "description", "better_when")} for f in load_fields()]


@server.tool()
def decode_policy(path: str) -> dict:
    """Decode one policy file (inside the allowed folder) into cited facts. Each fact has value, quote, page, verified."""
    return {"findings": [asdict(f) for f in _decode(path)]}


@server.tool()
def compare_policies(path_a: str, path_b: str) -> dict:
    """Compare two policies field by field. Numbers are compared in code; unverified values are excluded."""
    llm = make_llm()
    rows = compare(_decode(path_a, llm), _decode(path_b, llm), load_fields())
    return {"rows": [{"field": r.field, "label": r.label, "status": r.status, "note": r.note,
                      "a": asdict(r.a), "b": asdict(r.b)} for r in rows]}


if __name__ == "__main__":
    server.run()
