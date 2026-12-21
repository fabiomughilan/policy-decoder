# Design decisions: ontology vs RAG vs prompt
| Fact | Where it lives | Why |
|---|---|---|
| Which fields matter (sum insured, co-pay, ...) | Ontology | Stable vocabulary reused across insurers; easy to review by a domain expert |
| The policy's actual terms | Retrieved/pasted policy text (RAG-style context) | Changes per document; must be quoted, not remembered |
| Output rules ("quote verbatim", "null if absent") | Prompt | Behavior instructions, cheap to iterate |
| Arithmetic / comparisons | Code (future tool) | LLMs shouldn't do exact math |
## Open questions
- Should synonyms (e.g. "cooling period") be matched in code before the prompt?
- How to score partial matches on list-like fields (exclusions)?

## Update: retrieval is now implemented
| Question | Decision | Evidence / reasoning |
|---|---|---|
| Whole policy in prompt, or retrieve excerpts? | Default stays **whole policy** for short documents; RAG mode is available | Retrieval can drop the one clause that matters. Recall@3 is in docs/CHUNKING_REPORT.md; use RAG only when documents exceed the model context or cost matters |
| Chunk across pages? | **No**, chunks never cross a page | Citations must name an exact page, and the grounding check verifies quotes per page |
| What happens when a quote fails verification? | One bounded **repair** pass, then flag UNVERIFIED | Cheap recovery for misquotes, never silently accepts unproven facts |
| Who does arithmetic/comparison? | Code (`compare.py`) | Models misread numbers; regression report shows this failure class |
| Open question | Does a real embedding model beat the hash baseline on real policies? | Needs real labeled policies and the `--with-minilm` run |
