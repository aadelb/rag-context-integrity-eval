"""BM25 retrieval over the bundled corpus."""

from __future__ import annotations

import re

from rank_bm25 import BM25Okapi

from rag_ci_eval.schema import Document

DEFAULT_TOP_K = 3
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenise(text: str) -> list[str]:
    """Lower-case alphanumeric tokens, the only preprocessing BM25 sees."""
    return _TOKEN_RE.findall(text.lower())


class BM25Retriever:
    """Deterministic BM25 (Okapi) retriever over a fixed document list."""

    def __init__(self, documents: list[Document]) -> None:
        if not documents:
            raise ValueError("Cannot build a retriever over an empty corpus")
        self._documents = documents
        self._index = BM25Okapi([tokenise(f"{doc.title} {doc.body}") for doc in documents])

    def retrieve(self, query: str, top_k: int = DEFAULT_TOP_K) -> list[Document]:
        """Return the ``top_k`` documents ranked by BM25 score (stable on ties)."""
        if top_k < 1:
            raise ValueError("top_k must be at least 1")
        scores = self._index.get_scores(tokenise(query))
        ranked = sorted(range(len(self._documents)), key=lambda i: (-float(scores[i]), i))
        return [self._documents[i] for i in ranked[:top_k]]
