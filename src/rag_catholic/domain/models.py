from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Literal


class Source(StrEnum):
    """Fuentes autorizadas del corpus."""

    CIC = "CIC"  # Catecismo de la Iglesia Catolica
    DSI = "DSI"  # Doctrina Social de la Iglesia
    CDC = "CDC"  # Codigo de Derecho Canonico


Mode = Literal["answer", "search"]

DISCLAIMER = (
    "Aviso: Esta respuesta es orientativa y se basa en las fuentes citadas. "
    "No sustituye el discernimiento personal, la dirección espiritual "
    "ni el sacramento de la confesión."
)


def normalize_reference(reference: str) -> str:
    """Normaliza una referencia para comparacion/IDs (espacios y forma)."""
    ref = unicodedata.normalize("NFC", reference or "").strip()
    ref = re.sub(r"\s+", " ", ref)
    return ref


def _slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = value.encode("ascii", "ignore").decode("ascii")
    value = value.upper()
    value = re.sub(r"[^A-Z0-9]+", "-", value).strip("-")
    return value or "OBRA"


def normalize_reference_for_id(reference: str) -> str:
    """Normaliza una referencia para componer un location_id estable."""
    ref = normalize_reference(reference)
    # Remove common markers but keep the semantic number/range.
    ref = ref.replace("§", "")
    ref = ref.replace("c.", "").replace("cc.", "")
    ref = ref.replace("Can.", "").replace("can.", "")
    ref = ref.strip()
    ref = re.sub(r"\s+", "", ref)
    return ref


def make_location_id(source: Source | str, work: str, reference: str) -> str:
    """Construye un identificador canónico estable para un pasaje."""
    src = Source(source).value
    work_slug = _slugify(work)
    ref = normalize_reference_for_id(reference)
    if not ref:
        raise ValueError("reference is required to build location_id")
    return f"{src}:{work_slug}:{ref}"


def _coerce_source(value: Source | str) -> Source:
    if isinstance(value, Source):
        return value
    try:
        return Source(value)
    except Exception as exc:  # pragma: no cover - defensive
        raise ValueError(f"Unknown source: {value}") from exc


def _coerce_sources(sources: list[Source | str] | None) -> list[Source] | None:
    if sources is None:
        return None
    if not isinstance(sources, list):
        raise ValueError("sources must be a list")
    return [_coerce_source(s) for s in sources]


@dataclass(slots=True)
class Document:
    id: str
    source: Source
    work: str
    path: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.source = _coerce_source(self.source)
        if not self.id:
            raise ValueError("document id is required")
        if not self.work.strip():
            raise ValueError("document work is required")
        if not self.path.strip():
            raise ValueError("document path is required")


@dataclass(slots=True)
class Chunk:
    id: str
    document_id: str
    source: Source
    work: str
    reference: str
    location_id: str
    text: str
    position: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.source = _coerce_source(self.source)
        self.reference = normalize_reference(self.reference)
        if not self.id:
            raise ValueError("chunk id is required")
        if not self.document_id:
            raise ValueError("chunk document_id is required")
        if not self.work.strip():
            raise ValueError("chunk work is required")
        if not self.reference:
            raise ValueError("chunk reference is required")
        if not self.location_id.strip():
            raise ValueError("chunk location_id is required")
        if not self.text.strip():
            raise ValueError("chunk text is required")
        if self.position < 0:
            raise ValueError("chunk position must be >= 0")


@dataclass(slots=True)
class Citation:
    source: Source
    work: str
    reference: str
    location_id: str
    excerpt: str
    chunk_id: str

    def __post_init__(self) -> None:
        self.source = _coerce_source(self.source)
        self.reference = normalize_reference(self.reference)
        if not self.location_id:
            raise ValueError("citation location_id is required")
        if not self.chunk_id:
            raise ValueError("citation chunk_id is required")

    def label(self) -> str:
        ref = self.reference
        if self.source == Source.CIC:
            # Ensure a § marker for CIC paragraph references.
            if not ref.startswith("§"):
                ref = f"§{ref}"
            return f"[CIC {ref}]"
        if self.source == Source.CDC:
            # Ensure canonical marker.
            if not re.match(r"^(c\.|cc\.)", ref):
                ref = f"c. {ref}"
            return f"[CDC {ref}]"
        # DSI: include work name for disambiguation.
        if not ref.startswith("§"):
            ref = f"§{ref}" if re.match(r"^\d", ref) else ref
        return f"[DSI {self.work} {ref}]"


@dataclass(slots=True)
class RetrievedChunk:
    chunk: Chunk
    score: float

    def __post_init__(self) -> None:
        if not isinstance(self.chunk, Chunk):
            raise ValueError("retrieved chunk must contain a Chunk")
        self.score = float(self.score)


@dataclass(slots=True)
class Query:
    question: str
    sources: list[Source] | None = None
    mode: Mode = "answer"
    top_k: int = 5

    def __post_init__(self) -> None:
        self.question = " ".join((self.question or "").split())
        if not self.question:
            raise ValueError("question must not be empty")
        if self.mode not in ("answer", "search"):
            raise ValueError("mode must be 'answer' or 'search'")
        if not isinstance(self.top_k, int) or not (1 <= self.top_k <= 20):
            raise ValueError("top_k must be an integer between 1 and 20")
        self.sources = _coerce_sources(self.sources)


@dataclass(slots=True)
class Answer:
    text: str
    citations: list[Citation] = field(default_factory=list)
    retrieved: list[RetrievedChunk] = field(default_factory=list)
    disclaimer: str = DISCLAIMER
