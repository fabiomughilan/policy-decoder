# Policy Decoder

Turns an insurance policy (PDF or text) into a structured card where **every fact carries a verbatim quote and page number**.
Anything the model cannot back with a quote that literally appears on the cited page is marked UNVERIFIED. Missing fields are reported as "not stated", never guessed.
Educational only; not insurance advice. Use public or synthetic documents, never real customers' data.

## How it works
`LangGraph: ingest -> extract -> report`
- `ontology/insurance.ttl` (RDF/Turtle) defines the fields; `ontology.py` reads them with SPARQL, and the prompt is built from it.
- `extract.py` asks Claude for value + quote + page per field; `verify.py` checks each quote against the page text.
- `eval.py` scores a golden set: accuracy, groundedness, hallucination count.

## Run
```
pip install -r requirements-dev.txt
set ANTHROPIC_API_KEY=...        (PowerShell: $env:ANTHROPIC_API_KEY="...")
set PYTHONPATH=src
python -m policy_decoder.cli data/samples/sample_health_policy.txt
pytest -q
python -m policy_decoder.eval          # offline replay (CI)
python -m policy_decoder.eval --live   # real model; costs API credits
```

## Honest limits
- CI replays recorded answers, so it tests the pipeline and the grounding checks, not model accuracy. Real accuracy comes from `--live` on a growing golden set (add policies + `*.golden.json`).
- v1 sends the whole policy in one prompt (fine for typical policies). Next: chunk + vector retrieval (Chroma), policy-vs-policy comparison, scanned-PDF OCR.

## Roadmap ideas
1. Add 20-50 real public policy wordings with hand-labeled goldens.
2. Compare two policies field by field.
3. Regression report when switching model versions.
4. Claim Denial Checker built on the same grounding layer.

## Compare two policies
```
python -m policy_decoder.cli data/samples/sample_health_policy.txt data/samples/sample_health_policy_b.txt
```
Each field is marked same / different / only in one / not stated / unverified, with the source quote and page for both sides.
Numbers (amounts, days, percentages) are compared in code, never by the model. Unverified values are excluded from the comparison.
The ontology's `betterWhen` hint only adds a neutral note such as "lower is usually more favorable"; the tool does not recommend a policy.

## Web app
```
pip install -r requirements-dev.txt
PYTHONPATH=src python -m uvicorn policy_decoder.web.app:app --port 8000
```
Pages: `/` landing, `/decode` upload + cited results, `/compare`, `/dashboard` (eval).
"Try the sample" buttons use recorded answers (no API key, no cost). Real uploads need `.env` (see `.env.example`).
Designed on Superdesign; limits: no scanned-PDF OCR, no auth or rate limiting, so do not expose it publicly with a paid API key as-is.

## Agent tooling, retrieval and evaluation

**MCP server** (`src/policy_decoder/mcp_server.py`) exposes `list_fields`, `decode_policy` and `compare_policies` to any MCP client.
File access is limited to `POLICY_DIR` (default `data/`), only `.pdf`/`.txt` up to 20 MB, transient model errors are retried with
exponential backoff (`retry.py`), and failures come back as clear tool errors without stack traces or secrets.
```
PYTHONPATH=src python -m policy_decoder.mcp_server        # stdio transport
```

**Graph** (`graph.py`): `ingest -> [retrieve] -> extract -> (unverified facts?) -> repair -> report`. The repair loop re-asks the model
only about facts whose quote is not on the cited page, at most `max_repairs` times; anything still unproven stays flagged UNVERIFIED.

**Retrieval** (`retrieval.py`): page-aware chunking, Chroma vector store, two embedders (`hash` offline baseline, `minilm` real sentence
embeddings). `Config(mode="rag")` sends the model only the retrieved excerpts. The default is still `mode="full"` (whole policy).
Chunking/embedding results: [docs/CHUNKING_REPORT.md](docs/CHUNKING_REPORT.md) (`python experiments/chunking.py`).

**Evaluation**: 13 golden policies (1 hand-written + 12 synthetic from `tools/make_synthetic.py`). Synthetic policies are template-based,
so they test plumbing and robustness, not real-world accuracy; see [docs/LABELING.md](docs/LABELING.md) for adding real public policies.
`python experiments/regression.py` writes a before/after diff with a cause label per regression (agent / grounding / data).
The committed report is a **demo** against a simulated degraded model; use `--live-model <name>` for a real model comparison.

**Not done yet:** OAuth, a workflow engine (Temporal/Airflow), real-policy accuracy numbers, and a measured minilm-vs-hash comparison
(needs a model download). The web app and CLI do not expose RAG mode yet.
