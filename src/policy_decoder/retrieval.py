"""Chunking + embeddings + Chroma retrieval, so the model sees only the passages relevant to each field."""
import math, re, uuid, zlib
from dataclasses import dataclass
from .ingest import Page


@dataclass
class Chunk:
    page: int
    text: str


def chunk_pages(pages: list[Page], size: int = 600, overlap: int = 100) -> list[Chunk]:
    """Split each page into ~size-char chunks on sentence-ish boundaries; never crosses pages (keeps citations exact)."""
    out = []
    for p in pages:
        text = re.sub(r"[ \t]+", " ", p.text).strip()
        if not text:
            continue
        start = 0
        while start < len(text):
            end = min(start + size, len(text))
            if end < len(text):  # prefer to cut at a sentence/line boundary near the end
                cut = max(text.rfind(". ", start, end), text.rfind("\n", start, end))
                if cut > start + size // 2:
                    end = cut + 1
            out.append(Chunk(p.num, text[start:end].strip()))
            if end >= len(text):
                break
            start = max(end - overlap, start + 1)
    return out


_WORD = re.compile(r"[a-z0-9%]+")


class HashEmbedder:
    """Offline, deterministic bag-of-words (+bigram) hashing embedder. A baseline, and what CI uses."""
    name = "hash"

    def __init__(self, dim: int = 512):
        self.dim = dim

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = []
        for t in texts:
            w = _WORD.findall(t.lower())
            v = [0.0] * self.dim
            for tok in w + [a + "_" + b for a, b in zip(w, w[1:])]:
                v[zlib.crc32(tok.encode()) % self.dim] += 1.0
            n = math.sqrt(sum(x * x for x in v)) or 1.0
            out.append([x / n for x in v])
        return out


class MiniLMEmbedder:
    """Chroma's default sentence embedding model (all-MiniLM-L6-v2, ONNX). Downloads weights on first use."""
    name = "minilm"

    def __init__(self):
        from chromadb.utils.embedding_functions import DefaultEmbeddingFunction
        self.fn = DefaultEmbeddingFunction()

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [list(map(float, v)) for v in self.fn(texts)]


EMBEDDERS = {"hash": HashEmbedder, "minilm": MiniLMEmbedder}


def field_query(field: dict) -> str:
    return " ".join([field["label"], field["description"], *field.get("synonyms", [])])


class Retriever:
    def __init__(self, pages: list[Page], size: int = 600, overlap: int = 100, embedder: str = "hash"):
        import chromadb
        self.chunks = chunk_pages(pages, size, overlap)
        self.embedder = EMBEDDERS[embedder]()
        self.col = chromadb.EphemeralClient().create_collection(f"pol-{uuid.uuid4().hex}", metadata={"hnsw:space": "cosine"})
        if self.chunks:
            self.col.add(ids=[str(i) for i in range(len(self.chunks))], documents=[c.text for c in self.chunks],
                         embeddings=self.embedder.embed([c.text for c in self.chunks]))

    def query(self, text: str, k: int = 3) -> list[Chunk]:
        if not self.chunks:
            return []
        res = self.col.query(query_embeddings=self.embedder.embed([text]), n_results=min(k, len(self.chunks)))
        return [self.chunks[int(i)] for i in res["ids"][0]]

    def for_fields(self, fields: list[dict], k: int = 3) -> dict[str, list[Chunk]]:
        return {f["id"]: self.query(field_query(f), k) for f in fields}


def context_text(retrieved: dict[str, list[Chunk]]) -> str:
    """Unique retrieved chunks, grouped by page, in page order. Page markers match the real pages so quotes verify."""
    seen, by_page = set(), {}
    for chunks in retrieved.values():
        for c in chunks:
            if (c.page, c.text) not in seen:
                seen.add((c.page, c.text))
                by_page.setdefault(c.page, []).append(c.text)
    return "\n\n".join(f"=== PAGE {pg} ===\n" + "\n...\n".join(ts) for pg, ts in sorted(by_page.items()))
