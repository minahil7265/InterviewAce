"""RAG over the project's own curated notes (data/knowledge/*.md).

Chunking: one chunk per '## ' section, so every chunk is a complete, citable topic.
Retrieval: BM25 always (offline, no API cost); if EMBEDDINGS_MODEL is set, vector search is
added and both rankings are merged with reciprocal-rank fusion (hybrid search).
Corrective step: if the best match is weak, we return found=False instead of loose text,
so the agent says "not in my notes" rather than inventing an answer.
"""
from __future__ import annotations

import re
import threading
from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from interviewace.config import KNOWLEDGE_DIR, get_embeddings

DOMAINS = {"dsa": "dsa.md", "dbms": "dbms.md", "system_design": "system_design.md", "hr": "hr_behavioral.md"}
_TOKEN = re.compile(r"[a-z0-9+#]+")
STOP = set(("a an the and or of to in is are for with on by as at be it this that what how why when which do does i you me my "
            "please explain tell give about "
            # common Roman Urdu filler words, so "recursion tree kya hota hai" searches for "recursion tree"
            "kya kia hai hain hota hoti hote ka ki ke ko mein me main se aur batao btao samjhao samjha mujhe kaise kese "
            "kyun kyu krna karna karo kro wala wali yeh ye woh wo ek bhi ho tha thi sath saath").split())


def tokenize(text: str) -> list[str]:
    return [t for t in _TOKEN.findall(text.lower()) if t not in STOP]


@dataclass
class Chunk:
    domain: str
    section: str
    text: str

    @property
    def source(self) -> str:
        return f"{DOMAINS[self.domain]} > {self.section}"


class KnowledgeBase:
    MIN_COVERAGE = 0.5  # share of query terms that must appear in the best chunk (corrective RAG)

    def __init__(self) -> None:
        self.chunks: list[Chunk] = []
        for domain, fname in DOMAINS.items():
            text = (KNOWLEDGE_DIR / fname).read_text(encoding="utf-8")
            for part in re.split(r"\n(?=## )", text):
                lines = part.strip().splitlines()
                if not lines or not lines[0].startswith("## "):
                    continue
                self.chunks.append(Chunk(domain, lines[0][3:].strip(), "\n".join(lines[1:]).strip()))
        self._tokens = [tokenize(f"{c.section} {c.section} {c.text}") for c in self.chunks]
        self._token_sets = [set(t) for t in self._tokens]
        self.bm25 = BM25Okapi(self._tokens)
        self._vectors = None
        self._lock = threading.Lock()

    def _vector_scores(self, query: str) -> list[float] | None:
        emb = get_embeddings()
        if emb is None:
            return None
        with self._lock:
            if self._vectors is None:
                self._vectors = emb.embed_documents([f"{c.section}\n{c.text}" for c in self.chunks])
        q = emb.embed_query(query)

        def cos(a, b):
            num = sum(x * y for x, y in zip(a, b))
            da = sum(x * x for x in a) ** 0.5
            db = sum(y * y for y in b) ** 0.5
            return num / (da * db) if da and db else 0.0

        return [cos(q, v) for v in self._vectors]

    def search(self, query: str, domain: str | None = None, k: int = 3) -> dict:
        if domain and domain not in DOMAINS:
            raise ValueError(f"domain must be one of {list(DOMAINS)}")
        bm = self.bm25.get_scores(tokenize(query))
        idx = [i for i in range(len(self.chunks)) if not domain or self.chunks[i].domain == domain]
        if not idx:
            return {"found": False, "results": []}
        best_bm = max(bm[i] for i in idx)
        vec = None
        try:
            vec = self._vector_scores(query)
        except Exception:  # embeddings API down → BM25 still works
            vec = None
        rank_bm = sorted(idx, key=lambda i: -bm[i])
        fused: dict[int, float] = {i: 1 / (60 + r) for r, i in enumerate(rank_bm)}
        if vec is not None:
            for r, i in enumerate(sorted(idx, key=lambda i: -vec[i])):
                fused[i] += 1 / (60 + r)
        top = sorted(idx, key=lambda i: -fused[i])[:k]
        q_terms = set(tokenize(query))
        coverage = len(q_terms & self._token_sets[rank_bm[0]]) / len(q_terms) if q_terms else 0.0
        strong_vec = vec is not None and max(vec[i] for i in idx) >= 0.55
        if (best_bm <= 0 or coverage < self.MIN_COVERAGE) and not strong_vec:
            return {"found": False, "results": [], "note": "No reliable match in the curated notes."}
        return {"found": True, "results": [
            {"source": self.chunks[i].source, "domain": self.chunks[i].domain,
             "text": self.chunks[i].text[:1800], "bm25": round(float(bm[i]), 2)} for i in top]}


_kb: KnowledgeBase | None = None


def kb() -> KnowledgeBase:
    global _kb
    if _kb is None:
        _kb = KnowledgeBase()
    return _kb
