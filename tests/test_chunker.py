from rag_catholic.domain.models import Document, Source
from rag_catholic.ingestion.chunker import chunk_document


def test_chunker_cic_preserves_paragraph_reference():
    doc = Document(
        id="cic-doc",
        source=Source.CIC,
        work="Catecismo de la Iglesia Católica",
        path="cic.md",
        content=(
            "2357 La homosexualidad designa las relaciones entre hombres o mujeres. \n\n"
            "2358 Un número apreciable de hombres y mujeres presentan tendencias homosexuales.\n"
        ),
    )
    chunks = chunk_document(doc)
    assert len(chunks) == 2
    assert chunks[0].reference == "2357"
    assert chunks[0].location_id == "CIC:CATECISMO-DE-LA-IGLESIA-CATOLICA:2357"
    assert chunks[0].source == Source.CIC
    assert "2357" in chunks[0].text


def test_chunker_cdc_preserves_canon_reference():
    doc = Document(
        id="cdc-doc",
        source=Source.CDC,
        work="Código de Derecho Canónico",
        path="cdc.md",
        content=(
            "Can. 1397 Quien comete homicidio debe ser castigado.\n\n"
            "Can. 1398 Quien procura el aborto incurre en excomunión.\n"
        ),
    )
    chunks = chunk_document(doc)
    assert len(chunks) == 2
    assert chunks[0].reference == "Can. 1397"
    assert chunks[0].location_id == "CDC:CODIGO-DE-DERECHO-CANONICO:1397"
    assert chunks[1].reference == "Can. 1398"


def test_chunker_dsi_preserves_reference():
    doc = Document(
        id="dsi-doc",
        source=Source.DSI,
        work="Compendio de la DSI",
        path="dsi.md",
        content="123 La persona es el fundamento.\n\n124 La dignidad es inviolable.\n",
    )
    chunks = chunk_document(doc)
    assert len(chunks) == 2
    assert chunks[0].reference == "123"
    assert chunks[0].location_id == "DSI:COMPENDIO-DE-LA-DSI:123"


def test_chunker_is_deterministic():
    doc = Document(
        id="cic-doc",
        source=Source.CIC,
        work="Catecismo",
        path="cic.md",
        content="10 Primer parrafo.\n\n11 Segundo parrafo.\n",
    )
    a = chunk_document(doc)
    b = chunk_document(doc)
    assert [c.id for c in a] == [c.id for c in b]
    assert [c.location_id for c in a] == [c.location_id for c in b]
