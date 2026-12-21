from policy_decoder.ingest import Page, load_pages
from policy_decoder.retrieval import chunk_pages, HashEmbedder, Retriever, context_text
from policy_decoder.ontology import load_fields
from pathlib import Path

SAMPLE = Path(__file__).resolve().parents[1] / "data/samples/sample_health_policy.txt"


def test_chunks_never_cross_pages_and_respect_size():
    pages = [Page(1, "Sentence one. " * 60), Page(2, "Other page text. " * 10)]
    chunks = chunk_pages(pages, size=200, overlap=30)
    assert {c.page for c in chunks} == {1, 2} and all(len(c.text) <= 200 for c in chunks)


def test_hash_embedder_is_deterministic_and_normalized():
    e = HashEmbedder()
    a, b = e.embed(["co-payment of 20%"]), e.embed(["co-payment of 20%"])
    assert a == b and abs(sum(x * x for x in a[0]) - 1) < 1e-6


def test_retrieval_finds_the_right_page():
    pages = load_pages(SAMPLE)
    r = Retriever(pages, size=300, overlap=50)
    by_id = {f["id"]: f for f in load_fields()}
    top = r.for_fields([by_id["co_pay"]], k=1)["co_pay"][0]
    assert top.page == 2 and "co-payment" in top.text.lower()


def test_context_text_has_page_markers():
    pages = load_pages(SAMPLE)
    ctx = context_text(Retriever(pages, size=300).for_fields(load_fields(), k=2))
    assert "=== PAGE 2 ===" in ctx
