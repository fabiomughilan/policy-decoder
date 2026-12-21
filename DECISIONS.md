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
