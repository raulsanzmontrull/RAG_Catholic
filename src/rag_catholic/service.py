from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from rag_catholic.domain.models import Answer, Document, Query, RetrievedChunk
from rag_catholic.domain.policies import validate_citations_are_grounded
from rag_catholic.generation.generator import AnswerGenerator
from rag_catholic.ingestion.chunker import chunk_document
from rag_catholic.retrieval.retriever import Embedder, Retriever
from rag_catholic.retrieval.vector_store import VectorStore


@dataclass
class RagService:
    store: VectorStore
    embedder: Embedder
    generator: AnswerGenerator

    def __post_init__(self) -> None:
        self.retriever = Retriever(store=self.store, embedder=self.embedder)

    def ingest_document(self, document: Document) -> int:
        chunks = chunk_document(document)
        vectors = self.embedder.embed_texts([c.text for c in chunks])
        self.store.upsert(chunks, vectors)
        return len(chunks)

    def ingest_documents(self, documents: Iterable[Document]) -> int:
        total = 0
        for doc in documents:
            total += self.ingest_document(doc)
        return total

    def search(self, query: Query) -> list[RetrievedChunk]:
        return self.retriever.retrieve(query)

    def ask(self, query: Query) -> Answer:
        retrieved = self.retriever.retrieve(query)
        answer = self.generator.generate(query, retrieved)
        validate_citations_are_grounded(answer.citations, [r.chunk for r in retrieved])
        return answer
