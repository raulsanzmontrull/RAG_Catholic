from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from rag_catholic.domain.models import Query, RetrievedChunk
from rag_catholic.retrieval.vector_store import VectorStore


class Embedder(Protocol):
    def embed_texts(self, texts: Sequence[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...


@dataclass
class Retriever:
    store: VectorStore
    embedder: Embedder

    def retrieve(self, query: Query) -> list[RetrievedChunk]:
        query_vector = self.embedder.embed_query(query.question)
        results = self.store.search(query_vector, top_k=query.top_k, sources=query.sources)
        return [RetrievedChunk(chunk=chunk, score=score) for chunk, score in results]
