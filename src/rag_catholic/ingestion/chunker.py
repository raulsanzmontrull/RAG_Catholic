from __future__ import annotations

import hashlib
import re
from collections.abc import Iterable

from rag_catholic.domain.models import (
    Chunk,
    Document,
    Source,
    make_location_id,
    normalize_reference,
)

_CIC_REF_RE = re.compile(r"^(?:§\s*)?(?P<ref>\d{1,4}[a-z]?)(?:\s+|$)")
_CDC_REF_RE = re.compile(r"^(?P<ref>(?:Can\.|c\.)\s*\d+[a-z]?(?:\s*-\s*\d+[a-z]?)?)", re.IGNORECASE)
_DSI_REF_RE = re.compile(r"^(?:§\s*)?(?P<ref>\d{1,4}[a-z]?)(?:\s+|$)")


def _split_blocks(text: str) -> list[str]:
    # Split on blank lines, keep non-empty blocks.
    blocks = re.split(r"\n\s*\n+", text.strip())
    return [b.strip() for b in blocks if b.strip()]


def _extract_reference(doc: Document, block: str, index: int) -> str:
    if doc.source == Source.CDC:
        m = _CDC_REF_RE.match(block)
        if m:
            return normalize_reference(m.group("ref"))
    if doc.source == Source.CIC:
        m = _CIC_REF_RE.match(block)
        if m:
            return m.group("ref")
    if doc.source == Source.DSI:
        m = _DSI_REF_RE.match(block)
        if m:
            return m.group("ref")
    # Fallback: synthetic stable reference.
    return f"auto-{index + 1}"


def _chunk_id(document_id: str, location_id: str, text: str) -> str:
    base = f"{document_id}|{location_id}|{' '.join(text.split())}"
    digest = hashlib.sha256(base.encode("utf-8")).hexdigest()[:16]
    return f"{document_id}:{digest}"


def chunk_document(document: Document) -> list[Chunk]:
    """Split a document into reference-preserving chunks.

    v1 heuristic: split by blank lines and extract a leading reference marker
    depending on the source. This keeps the reference unit as the primary chunk.
    """
    blocks = _split_blocks(document.content)
    chunks: list[Chunk] = []
    for i, block in enumerate(blocks):
        reference = _extract_reference(document, block, i)
        location_id = make_location_id(document.source, document.work, reference)
        chunk_id = _chunk_id(document.id, location_id, block)
        chunks.append(
            Chunk(
                id=chunk_id,
                document_id=document.id,
                source=document.source,
                work=document.work,
                reference=reference,
                location_id=location_id,
                text=block,
                position=i,
                metadata={
                    "path": document.path,
                    **document.metadata,
                },
            )
        )
    return chunks


def chunk_documents(documents: Iterable[Document]) -> list[Chunk]:
    out: list[Chunk] = []
    for doc in documents:
        out.extend(chunk_document(doc))
    return out
