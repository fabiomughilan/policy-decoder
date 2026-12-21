"""Deployment entrypoint (Vercel looks for `app` in index.py). Local: PYTHONPATH=src uvicorn policy_decoder.web.app:app"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))
from policy_decoder.web.app import app  # noqa: E402,F401
