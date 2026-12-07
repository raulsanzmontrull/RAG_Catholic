import pytest

from rag_catholic.domain.models import Chunk, Citation, Source
from rag_catholic.domain.policies import validate_citations_are_grounded


def _chunk(location_id: str, ref: str = "§1") -> Chunk:
    return Chunk(
        id=f"chunk-{location_id}",
        document_id="doc1",
        source=Source.CIC,
        work="Catecismo",
        reference=ref,
        location_id=location_id,
        text="Texto de prueba",
    )


def test_grounded_citations_pass():
    chunks = [_chunk("CIC:CATECISMO:1"), _chunk("CIC:CATECISMO:2", "§2")]
    citations = [
        Citation(
            source=Source.CIC,
            work="Catecismo",
            reference="§1",
            location_id="CIC:CATECISMO:1",
            excerpt="Texto",
            chunk_id="chunk-CIC:CATECISMO:1",
        )
    ]
    validate_citations_are_grounded(citations, chunks)  # no raise


def test_ungrounded_citation_raises():
    chunks = [_chunk("CIC:CATECISMO:1")]
    citations = [
        Citation(
            source=Source.CIC,
            work="Catecismo",
            reference="§999",
            location_id="CIC:CATECISMO:999",
            excerpt="Texto inventado",
            chunk_id="fake",
        )
    ]
    with pytest.raises(ValueError):
        validate_citations_are_grounded(citations, chunks)
