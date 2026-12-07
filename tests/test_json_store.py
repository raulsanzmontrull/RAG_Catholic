from rag_catholic.domain.models import Chunk, Source
from rag_catholic.retrieval.vector_store import InMemoryVectorStore, JsonVectorStore


def test_json_store_roundtrip(tmp_path):
    store = InMemoryVectorStore()
    chunks = [
        Chunk(
            id="c1",
            document_id="d1",
            source=Source.CIC,
            work="Catecismo",
            reference="1",
            location_id="CIC:CATECISMO:1",
            text="Texto uno",
        ),
        Chunk(
            id="c2",
            document_id="d1",
            source=Source.CDC,
            work="CDC",
            reference="c. 1",
            location_id="CDC:CDC:1",
            text="Texto dos",
        ),
    ]
    vectors = [[1.0, 0.0], [0.0, 1.0]]
    store.upsert(chunks, vectors)

    path = tmp_path / "index.json"
    JsonVectorStore.save_from_memory(store, path)

    loaded = JsonVectorStore.load(path)
    results = loaded.search([1.0, 0.0], top_k=1)
    assert len(results) == 1
    assert results[0][0].id == "c1"
