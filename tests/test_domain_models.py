import pytest

from rag_catholic.domain.models import (
    Answer,
    Chunk,
    Citation,
    Query,
    RetrievedChunk,
    Source,
    make_location_id,
    normalize_reference,
)


def test_source_enum_values():
    assert Source.CIC.value == "CIC"
    assert Source.DSI.value == "DSI"
    assert Source.CDC.value == "CDC"


def test_normalize_reference_strips_and_collapses():
    assert normalize_reference("  § 2357  ") == "§ 2357"
    assert normalize_reference("c.   1398") == "c. 1398"


def test_make_location_id_is_stable():
    loc = make_location_id(Source.CIC, "Catecismo de la Iglesia Catolica", "§2357")
    assert loc == "CIC:CATECISMO-DE-LA-IGLESIA-CATOLICA:2357"


def test_query_defaults():
    q = Query(question="¿Qué dice el catecismo sobre la mentira?")
    assert q.mode == "answer"
    assert q.top_k == 5
    assert q.sources is None


def test_query_rejects_empty_question():
    with pytest.raises(ValueError):
        Query(question="   ")


def test_query_rejects_invalid_top_k():
    with pytest.raises(ValueError):
        Query(question="Pregunta", top_k=0)
    with pytest.raises(ValueError):
        Query(question="Pregunta", top_k=21)


def test_query_rejects_unknown_source():
    with pytest.raises(ValueError):
        Query(question="Pregunta", sources=["CIC", "BIBLIA"])  # type: ignore[list-item]


def test_query_accepts_valid_sources():
    q = Query(question="Pregunta", sources=[Source.CDC, "CIC"])
    assert q.sources == [Source.CDC, Source.CIC]


def test_chunk_requires_reference_metadata():
    with pytest.raises(ValueError):
        Chunk(
            id="1",
            document_id="doc",
            source=Source.CIC,
            work="Catecismo",
            reference="",
            location_id="CIC:CATECISMO:1",
            text="texto",
        )


def test_citation_format_cic():
    c = Citation(
        source=Source.CIC,
        work="Catecismo de la Iglesia Católica",
        reference="§2357",
        location_id="CIC:CATECISMO:2357",
        excerpt="...",
        chunk_id="c1",
    )
    assert c.label() == "[CIC §2357]"


def test_citation_format_cdc():
    c = Citation(
        source=Source.CDC,
        work="Código de Derecho Canónico",
        reference="c. 1398",
        location_id="CDC:CODIGO:1398",
        excerpt="...",
        chunk_id="c1",
    )
    assert c.label() == "[CDC c. 1398]"


def test_citation_format_dsi():
    c = Citation(
        source=Source.DSI,
        work="Compendio de la DSI",
        reference="§123",
        location_id="DSI:COMPENDIO-DSI:123",
        excerpt="...",
        chunk_id="c1",
    )
    assert c.label() == "[DSI Compendio de la DSI §123]"


def test_answer_has_disclaimer_and_citations():
    chunk = Chunk(
        id="c1",
        document_id="d1",
        source=Source.CIC,
        work="Catecismo",
        reference="§1",
        location_id="CIC:CATECISMO:1",
        text="Texto",
    )
    answer = Answer(
        text="Respuesta.",
        citations=[
            Citation(
                source=Source.CIC,
                work="Catecismo",
                reference="§1",
                location_id="CIC:CATECISMO:1",
                excerpt="Texto",
                chunk_id="c1",
            )
        ],
        retrieved=[RetrievedChunk(chunk=chunk, score=0.9)],
        disclaimer="Aviso",
    )
    assert answer.disclaimer == "Aviso"
    assert answer.citations[0].location_id == "CIC:CATECISMO:1"
