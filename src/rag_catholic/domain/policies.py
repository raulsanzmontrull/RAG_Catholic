from __future__ import annotations

from collections.abc import Iterable

from .models import DISCLAIMER, Chunk, Citation


def validate_citations_are_grounded(
    citations: Iterable[Citation], retrieved_chunks: Iterable[Chunk]
) -> None:
    """Ensure every citation points to a retrieved chunk (R2)."""
    allowed = {chunk.location_id for chunk in retrieved_chunks}
    bad = [c.location_id for c in citations if c.location_id not in allowed]
    if bad:
        raise ValueError(f"Citations not grounded in retrieved chunks: {bad}")


def default_disclaimer() -> str:
    return DISCLAIMER


def insufficient_evidence_message() -> str:
    return (
        "No he encontrado fundamento suficiente en el corpus indexado para responder con "
        "seguridad. Puedes reformular la pregunta o acotar la fuente (CIC, DSI, CDC). "
        "Si se trata de un caso personal, conviene contrastarlo con un sacerdote o acompañante."
    )
