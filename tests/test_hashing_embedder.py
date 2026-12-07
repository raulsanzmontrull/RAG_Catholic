from rag_catholic.retrieval.embedder import HashingEmbedder


def test_hashing_embedder_is_deterministic():
    emb = HashingEmbedder(dim=64)
    v1 = emb.embed_query("respeto a la reputación")
    v2 = emb.embed_query("respeto a la reputación")
    assert v1 == v2
    assert len(v1) == 64


def test_hashing_embedder_similar_texts_closer():
    emb = HashingEmbedder(dim=256)
    q = emb.embed_query("aborto excomunión")
    a = emb.embed_query("quien procura el aborto incurre en excomunión")
    b = emb.embed_query("el respeto de la reputación prohíbe la calumnia")

    def dot(x, y):
        return sum(i * j for i, j in zip(x, y, strict=True))

    assert dot(q, a) > dot(q, b)
