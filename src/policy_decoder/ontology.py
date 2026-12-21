"""Loads the field vocabulary from the OWL/RDF-style ontology (Turtle) with SPARQL."""
from pathlib import Path
import rdflib

DEFAULT = Path(__file__).resolve().parents[2] / "ontology" / "insurance.ttl"
QUERY = """
PREFIX ins: <http://example.org/insurance#>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
SELECT ?f ?label ?desc ?bw (GROUP_CONCAT(?syn; separator="|") AS ?syns) WHERE {
  ?f a ins:Field ; rdfs:label ?label ; ins:description ?desc .
  OPTIONAL { ?f ins:synonym ?syn }
  OPTIONAL { ?f ins:betterWhen ?bw }
} GROUP BY ?f ?label ?desc ?bw ORDER BY ?f
"""


def load_fields(path: Path = DEFAULT) -> list[dict]:
    g = rdflib.Graph()
    g.parse(path, format="turtle")
    out = []
    for f, label, desc, bw, syns in g.query(QUERY):
        out.append({"id": str(f).split("#")[-1], "label": str(label), "description": str(desc),
                    "synonyms": [s for s in str(syns or "").split("|") if s],
                    "better_when": str(bw) if bw else None})
    return out
