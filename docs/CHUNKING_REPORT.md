# Chunking and embedding experiment

Golden cases: 119 (policy, field) pairs from 13 policies (1 hand-written + synthetic). Synthetic policies share templates, so treat results as a method demo, not a benchmark.

| embedder | size | chunks/doc | recall@1 | recall@3 | secs |
|---|---|---|---|---|---|
| hash | 200 | 11.7 | 0.664 | 0.849 | 3.0 |
| hash | 400 | 5.3 | 0.697 | 0.966 | 0.4 |
| hash | 800 | 4.0 | 0.697 | 0.992 | 0.7 |
| hash | 1600 | 4.0 | 0.697 | 0.992 | 0.8 |

_Only the offline `hash` embedder was run. Re-run with `--with-minilm` for a real sentence-embedding comparison (downloads model weights)._
