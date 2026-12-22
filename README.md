# Policy Decoder

Turns an insurance policy (PDF or text) into a structured card where **every fact carries a verbatim quote and a page number**.
If the model cannot back a fact with a quote that literally appears on the cited page, the fact is shown as **UNVERIFIED**.
If the policy does not state something, the card says "not stated". The tool never guesses.

> Educational only, not insurance advice. It does not recommend products. Use public or synthetic documents, never real customers' data.

- **Live demo:** https://policy-decoder-murex.vercel.app (the sample buttons are free for everyone; real uploads need an access password)
- **Code:** https://github.com/fabiomughilan/policy-decoder
- **Scope today:** health insurance only (see [Limits](#honest-limits))

---

## 1. The problem and the idea

Insurance wordings are long and written to be skimmed past. People miss the clauses that matter: waiting periods, co-pay, room-rent caps, exclusions.
An LLM can summarize a policy, but a plain summary has no proof, and a wrong number in an insurance summary is harmful.

So the design rule is: **a fact is only shown as verified if its quote can be found, character for character (after whitespace normalisation), on the page the model cited.**
Everything else is flagged. That one rule drives the whole architecture below.

## 2. How it works

```mermaid
flowchart LR
  A[Policy PDF / TXT] --> B[ingest<br/>pages]
  B -->|mode = rag| C[retrieve<br/>Chroma top-k chunks]
  B -->|mode = full| D
  C --> D[extract<br/>LLM: value + quote + page per field]
  D --> E{verify<br/>quote on cited page?}
  E -->|all proven| G[report]
  E -->|some unproven, repairs left| F[repair<br/>re-ask only those fields]
  F --> E
  E -->|still unproven| G
  H[(ontology.ttl<br/>RDF fields)] -. SPARQL .-> D
```

1. **Ingest** (`ingest.py`): reads `.pdf` (pypdf) or `.txt` with `=== PAGE n ===` markers into numbered pages. Scanned PDFs (no text) are rejected with a clear message.
2. **Ontology** (`ontology/insurance.ttl`, `ontology.py`): the 10 health fields to extract (sum insured, premium, initial waiting period, pre-existing waiting period, co-pay, room-rent limit, sub-limits, exclusions, claim process, free-look period) are defined in RDF/Turtle with labels, descriptions, synonyms and a `betterWhen` hint. They are read with **SPARQL** (rdflib) and the extraction prompt is built from them, so adding a field means editing the ontology, not the code.
3. **Retrieve (optional)** (`retrieval.py`): page-aware chunking and a Chroma vector store. In `rag` mode the model sees only the excerpts most relevant to each field. Default is `full` (whole policy in the prompt).
4. **Extract** (`extract.py`): the model returns JSON with `value`, `quote` and `page` for each field, or nulls when the policy is silent. Each finding is checked by `verify.py`.
5. **Verify** (`verify.py`): `quote_on_page` normalises whitespace/case and checks the quote is a substring of the cited page. This is plain code, not another model call.
6. **Repair** (`graph.py`): facts whose quote failed verification get **one bounded retry** where the model is shown only those fields and asked for a corrected verbatim quote or null. Anything still unproven stays UNVERIFIED.
7. **Report / Compare** (`graph.py`, `compare.py`): renders the cited card, or compares two policies field by field. Numbers (amounts, days, percentages) are parsed and compared **in code**, never by the model. Unverified values are excluded from numeric comparison. Statuses: same / different / only in A / only in B / not stated / unverified. The ontology hint only adds neutral notes like "lower is usually more favourable"; the tool never picks a winner.

The pipeline is a **LangGraph** state graph with conditional edges (`extract -> repair -> extract` loop, optional `retrieve` node).

## 3. What we used

| Area | Technology | Why |
|---|---|---|
| Language | Python 3.12, type annotations, dataclasses | Job-relevant, readable |
| Agent graph | **LangGraph** | Explicit nodes/edges, conditional repair loop |
| LLM access | **Anthropic Python SDK** pointed at any Anthropic-compatible `/v1/messages` endpoint via `.env` | Swap models without code changes. Currently **DeepSeek-V4-Flash** on the TokenLab endpoint; the default fallback is `claude-opus-5-5` |
| Knowledge | **RDF/Turtle ontology + SPARQL** (rdflib) | Stable, reviewable vocabulary that drives prompts and comparisons |
| Retrieval | **Chroma** (vector DB) + two embedders: offline `hash` baseline and `minilm` (all-MiniLM-L6-v2) | Chunking and embedding experiments |
| Tool serving | **MCP** (Model Context Protocol) server, `mcp` SDK v2 `MCPServer` | Lets any agent or IDE call the decoder as tools |
| PDF text | pypdf | Page-numbered text |
| Web API | **FastAPI** + uvicorn + python-multipart | Upload endpoints, safeguards |
| Frontend | Plain HTML/CSS/JS, Tailwind (CDN), iconify, a small `theme.css` + `motion.js` | No build step; pages render model output with `textContent` (safe from HTML injection) |
| Design | **Superdesign** (canvas drafts) for the landing page and design system | Landing page generated from a written design system; other pages hand-built to the same spec |
| Testing | **pytest**, FastAPI TestClient/httpx | 57 tests |
| CI | GitHub Actions | Tests, offline golden eval, regression demo on every push |
| Hosting | **Vercel** (Python runtime, `index.py` entrypoint) | Public demo |
| Source control | Git + GitHub (`gh` CLI) | Public repo |

## 4. How we built it (in order)

1. **Scaffold the core.** Ontology + SPARQL loader, page ingest, extraction prompt, grounding verifier, LangGraph pipeline, CLI.
2. **Evaluation first.** `eval.py` scores a golden set on accuracy, **groundedness** (verified / stated) and **hallucinations** (stated but unverified). A `FakeLLM` replays recorded answers so CI and demo buttons are free and deterministic. `--live` runs the real model.
3. **Policy comparison.** `compare.py` parses amounts/days/percentages and compares in code, with neutral notes only.
4. **Model endpoint.** `llm.py` reads `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` from a git-ignored `.env`. A live golden run with DeepSeek-V4-Flash scored 10/10 correct, 10/10 verified, 0 hallucinated on the hand-written policy.
5. **Web app.** Four pages (landing, decode, compare, evaluation dashboard) designed with Superdesign, then built on FastAPI. Added the Warm Sunrise colours and polished, reduced-motion-aware animation in `static/theme.css` and `motion.js`.
6. **Agent tooling and RAG.** MCP server with retries and a path guard; Chroma retrieval and RAG mode; chunk-size/embedder experiment; 12 synthetic golden policies; the verify-and-repair loop; a model **regression report** that labels each regression as `agent`, `grounding` or `data`.
7. **Deploy.** Vercel entrypoint, runtime dependencies in `pyproject.toml`, and an access password plus rate limits on every endpoint that spends model credits.

## 5. Repository map

```
ontology/insurance.ttl        field vocabulary (RDF/Turtle)
src/policy_decoder/
  ingest.py extract.py verify.py   read pages, ask the model, prove the quotes
  graph.py                         LangGraph pipeline, repair loop, Config(mode, chunking, k, repairs)
  compare.py                       code-side comparison of two policies
  ontology.py                      SPARQL loader
  retrieval.py                     chunking, Chroma, embedders, RAG context
  llm.py retry.py                  model client (.env), FakeLLM/ScriptedLLM, backoff retry
  mcp_server.py                    MCP tools: list_fields, decode_policy, compare_policies
  eval.py regression.py            golden-set scoring, before/after diff with cause labels
  cli.py                           one policy = decode, two = compare
  web/app.py                       FastAPI, safeguards, access guard
  web/pages/*.html web/static/*    the four pages, theme and motion
data/samples/                      synthetic health policies (hand-written)
data/synthetic/                    12 generated policies
tests/                             pytest suites + golden/*.golden.json and *.fake.json
tools/make_synthetic.py            deterministic synthetic golden-set generator (seed 42)
experiments/chunking.py regression.py   experiments that write docs/*.md reports
docs/                              CHUNKING_REPORT, REGRESSION_REPORT (demo), LABELING guide
DECISIONS.md                       ontology vs RAG vs prompt reasoning
index.py pyproject.toml requirements*.txt .vercelignore    deployment
```

## 6. Run it locally

```powershell
pip install -r requirements-dev.txt
copy .env.example .env             # then fill in LLM_API_KEY (the file is git-ignored)
$env:PYTHONPATH = "src"

python -m policy_decoder.cli data/samples/sample_health_policy.txt            # decode one
python -m policy_decoder.cli data/samples/sample_health_policy.txt data/samples/sample_health_policy_b.txt   # compare two
python -m uvicorn policy_decoder.web.app:app --port 8000                      # web app
python -m policy_decoder.mcp_server                                           # MCP server (stdio)
pytest -q                                                                     # 57 tests
python -m policy_decoder.eval                                                 # offline golden replay
python -m policy_decoder.eval --live                                          # real model, costs credits
python experiments/chunking.py                                                # chunking experiment
python experiments/regression.py                                              # regression report (demo)
```

`.env` settings: `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`. Any Anthropic-compatible endpoint works. Never commit `.env`.

## 7. The web app

Pages: `/` landing, `/decode` upload + cited results, `/compare` two-policy table, `/dashboard` evaluation.

- **Sample buttons** replay recorded answers: no key, no cost, work for everyone.
- **Safeguards on upload:** only `.pdf`/`.txt`, 20 MB limit, 150,000-character cap (refused, never silently truncated), under 50 characters of text is rejected as a likely scan, temp files deleted in a `finally` block, model failures return a generic 502 without internals, missing model config returns 503.
- **Access control for paid endpoints** (`/api/decode`, `/api/compare`, `/api/eval/live`): require an `X-App-Password` header (the pages prompt for it on a 401). On Vercel they are disabled if no password is configured. Limits: 10 requests per hour per address (2 for live eval) and a 15-minute lockout after 8 wrong passwords. These counters live in memory per server instance, so on serverless they are best effort; also set a spending cap at the model provider.
- **Dashboard:** by default shows a replay of recorded answers. It proves the pipeline and grounding checks work, not model accuracy. "Run live eval" calls the real model.

## 8. MCP server

`src/policy_decoder/mcp_server.py` exposes three tools to any MCP client:

| Tool | Purpose |
|---|---|
| `list_fields` | the fields in the ontology |
| `decode_policy(path)` | cited findings for one policy file |
| `compare_policies(path_a, path_b)` | field-by-field comparison |

Production-style handling: file access limited to `POLICY_DIR` (default `data/`) with traversal and absolute-path rejection, `.pdf`/`.txt` only, 20 MB cap, **retry with exponential backoff only for transient errors** (connection, timeout, rate limit, 5xx, never auth or bad request), and failures returned as clear tool errors with no stack traces or secrets.

## 9. Evaluation

- **Golden set:** 13 policies (130 field labels): 1 hand-written plus 12 generated by `tools/make_synthetic.py` with varied phrasing, distractor numbers (for example an optional rider's sum insured) and optional fields.
- **Metrics:** accuracy, groundedness, hallucination count; per-policy and per-field results on the dashboard.
- **CI replay:** `python -m policy_decoder.eval` replays recorded answers, so CI tests the plumbing and the grounding checks, **not** the model.
- **Regression report** (`python experiments/regression.py`): diffs two runs per field and labels each regression: `data` (expected value not in the document, so the label is wrong), `grounding` (quote not on the cited page, including a right value that lost its proof), or `agent` (real quote but wrong or missing value). The committed report compares recorded answers with a deliberately degraded copy and is marked **DEMO**. Run `--live-model <name>` for a real model comparison.
- **Chunking experiment** (`docs/CHUNKING_REPORT.md`): recall@1 and recall@3 for four chunk sizes with the offline embedder. recall@3 rises from 0.85 (200 chars) to about 0.99 (800+ chars).
- **Adding real policies:** see [docs/LABELING.md](docs/LABELING.md).

## 10. Key design decisions

Full reasoning is in [DECISIONS.md](DECISIONS.md). In short:

- **Ontology** holds stable vocabulary (which fields matter). **Policy text** holds changing facts and must be quoted, never remembered. **Prompt** holds behaviour rules ("quote verbatim", "null if absent"). **Code** does arithmetic and comparison.
- Default is whole-policy prompting for typical lengths. Retrieval can drop the one clause that matters, so RAG mode is opt-in.
- Chunks never cross pages, so citations and the grounding check stay exact.
- A failed quote gets one bounded repair, then it is flagged. Unproven facts are never silently accepted.

## 11. Honest limits

- **Health insurance only.** Motor, term and life need their own ontologies, fields and samples.
- **Accuracy is not proven on real policies.** Only one document is hand-written, and the other 12 are template-generated. A live run can still leave a field unverified (one 9-of-10 run was seen on the deployed site); that is the grounding check working, but it shows the model is not perfect.
- The synthetic policies test plumbing and robustness, not real-world wording variety.
- The committed regression report is a simulated demo. The `minilm` embedder has not been compared yet (it needs a model download).
- RAG mode is not exposed in the CLI or web app yet. No scanned-PDF OCR. Vercel limits request bodies to about 4.5 MB.
- No OAuth and no workflow engine (Temporal/Airflow). Rate limits are best effort on serverless.

## 12. Roadmap

1. Add motor, term and life ontologies, samples and goldens, with a policy-type selector.
2. Collect 15-20 real public policy wordings, hand-label them with review, and report measured accuracy with the failures listed.
3. Run the live model-vs-model regression and the `minilm` comparison.
4. Expose RAG mode in the app; add scanned-PDF OCR.
5. Shared rate limiting (a small database) and real user sign-in.
6. Claim Denial Checker built on the same grounding layer.
