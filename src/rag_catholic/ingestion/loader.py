from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from rag_catholic.domain.models import Document, Source

_FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)


def _parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    m = _FRONTMATTER_RE.match(text)
    if not m:
        return {}, text
    raw = m.group(1)
    body = m.group(2)
    meta: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        meta[key.strip().lower()] = value.strip().strip('"').strip("'")
    return meta, body


def _infer_source_from_name(name: str) -> Source | None:
    upper = name.upper()
    if "CIC" in upper or "CATECISMO" in upper:
        return Source.CIC
    if "CDC" in upper or "CANON" in upper:
        return Source.CDC
    if "DSI" in upper or "DOCTRINA_SOCIAL" in upper or "COMPENDIO" in upper:
        return Source.DSI
    return None


def load_document(
    path: str | Path, *, source: Source | str | None = None, work: str | None = None
) -> Document:
    """Load a markdown/text document with required metadata.

    Supported format (preferred):
    ---
    source: CIC|DSI|CDC
    work: Nombre de la obra
    ---
    <contenido>

    If frontmatter is missing, `source` and `work` must be provided as args.
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    meta, body = _parse_frontmatter(text)

    meta_source = meta.get("source")
    meta_work = meta.get("work")
    resolved_source = source or meta_source or _infer_source_from_name(p.name)
    resolved_work = work or meta_work

    if not resolved_source:
        raise ValueError("Document source is required (frontmatter 'source' or argument)")
    if not resolved_work:
        raise ValueError("Document work is required (frontmatter 'work' or argument)")

    src = Source(resolved_source)
    doc_id = meta.get("id") or f"{src.value}:{p.stem}"
    metadata: dict[str, Any] = {k: v for k, v in meta.items() if k not in {"source", "work", "id"}}
    return Document(
        id=doc_id,
        source=src,
        work=resolved_work,
        path=str(p),
        content=body.strip(),
        metadata=metadata,
    )
