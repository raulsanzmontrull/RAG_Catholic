from rag_catholic.domain.models import Document, Query, Source
from rag_catholic.generation.generator import TemplateAnswerGenerator
from rag_catholic.ingestion.chunker import chunk_document
from rag_catholic.retrieval.retriever import Retriever
from rag_catholic.retrieval.vector_store import InMemoryVectorStore
from rag_catholic.service import RagService


class FakeEmbedder:
    """Deterministic toy embedder for tests (no external services).

    It maps tokens to a small bag-of-words vector so that chunks containing
    the query terms score higher.
    """

    def __init__(self, vocab: list[str]):
        self.vocab = vocab

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            lower = text.lower()
            vectors.append([1.0 if token in lower else 0.0 for token in self.vocab])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


def _sample_docs():
    return [
        Document(
            id="doc-cic",
            source=Source.CIC,
            work="Catecismo de la Iglesia Católica",
            path="cic.md",
            content=(
                "2477 El respeto de la reputación de las personas hace prohibir toda actitud "
                "y toda palabra susceptible de causarle un perjuicio injusto.\n\n"
                "2478 Para evitar el juicio temerario, cada cual debe interpretar en buen "
                "sentido los pensamientos, las palabras y los actos de su prójimo.\n"
            ),
        ),
        Document(
            id="doc-cdc",
            source=Source.CDC,
            work="Código de Derecho Canónico",
            path="cdc.md",
            content=(
                "Can. 1398 Quien procura el aborto, si éste se produce, "
                "incurre en excomunión latae sententiae.\n"
            ),
        ),
    ]


def test_ingest_is_idempotent():
    store = InMemoryVectorStore()
    embedder = FakeEmbedder(["respeto", "aborto", "juicio"])
    docs = _sample_docs()
    chunks = []
    for doc in docs:
        chunks.extend(chunk_document(doc))
    vectors = embedder.embed_texts([c.text for c in chunks])

    store.upsert(chunks, vectors)
    count_first = len(store)
    store.upsert(chunks, vectors)
    count_second = len(store)

    assert count_first == 3
    assert count_second == 3


def test_retrieval_filters_by_source():
    store = InMemoryVectorStore()
    embedder = FakeEmbedder(["aborto", "respeto", "juicio"])
    docs = _sample_docs()
    chunks = []
    for doc in docs:
        chunks.extend(chunk_document(doc))
    store.upsert(chunks, embedder.embed_texts([c.text for c in chunks]))

    retriever = Retriever(store=store, embedder=embedder)
    results = retriever.retrieve(Query(question="aborto", sources=[Source.CDC], top_k=5))

    assert results
    assert all(r.chunk.source == Source.CDC for r in results)
    assert results[0].chunk.reference == "Can. 1398"


def test_retrieval_order_is_stable():
    store = InMemoryVectorStore()
    embedder = FakeEmbedder(["respeto", "reputación", "juicio"])
    doc = _sample_docs()[0]
    chunks = chunk_document(doc)
    store.upsert(chunks, embedder.embed_texts([c.text for c in chunks]))
    retriever = Retriever(store=store, embedder=embedder)

    q = Query(question="respeto reputación", sources=[Source.CIC], top_k=2)
    r1 = retriever.retrieve(q)
    r2 = retriever.retrieve(q)

    assert [r.chunk.id for r in r1] == [r.chunk.id for r in r2]


def test_service_search_returns_passages():
    store = InMemoryVectorStore()
    embedder = FakeEmbedder(["aborto", "respeto", "juicio"])
    service = RagService(store=store, embedder=embedder, generator=TemplateAnswerGenerator())
    for doc in _sample_docs():
        service.ingest_document(doc)

    result = service.search(
        Query(question="respeto reputación", sources=[Source.CIC], mode="search")
    )

    assert result
    assert result[0].chunk.source == Source.CIC
    assert result[0].chunk.location_id.startswith("CIC:")


def test_service_answer_includes_citations():
    store = InMemoryVectorStore()
    embedder = FakeEmbedder(["aborto", "respeto", "juicio"])
    service = RagService(store=store, embedder=embedder, generator=TemplateAnswerGenerator())
    for doc in _sample_docs():
        service.ingest_document(doc)

    answer = service.ask(Query(question="respeto reputación", sources=[Source.CIC], mode="answer"))

    assert answer.citations
    assert any(c.source == Source.CIC for c in answer.citations)
    assert all(c.location_id.startswith("CIC:") for c in answer.citations)
    assert "Aviso" in answer.disclaimer
    assert "[CIC" in answer.text


def test_service_answer_insufficient_evidence():
    store = InMemoryVectorStore()
    embedder = FakeEmbedder(["aborto", "respeto", "juicio"])
    service = RagService(store=store, embedder=embedder, generator=TemplateAnswerGenerator())
    # Ingest only CIC docs
    service.ingest_document(_sample_docs()[0])

    # Ask about something not present with a source filter that yields no support
    answer = service.ask(
        Query(question="pena canonica aborto", sources=[Source.CIC], mode="answer")
    )

    assert answer.citations == []
    assert "No he encontrado fundamento suficiente" in answer.text
