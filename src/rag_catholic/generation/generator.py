from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

from rag_catholic.domain.models import Answer, Citation, Query, RetrievedChunk
from rag_catholic.domain.policies import default_disclaimer, insufficient_evidence_message


class AnswerGenerator(Protocol):
    def generate(self, query: Query, retrieved: Sequence[RetrievedChunk]) -> Answer: ...


def _excerpt(text: str, limit: int = 160) -> str:
    clean = " ".join(text.split())
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


@dataclass
class TemplateAnswerGenerator:
    """Deterministic generator for tests/local use.

    It does not call an LLM. It composes a conservative answer that quotes the
    retrieved passages and attaches grounded citations.
    """

    min_score: float = 0.1

    def generate(self, query: Query, retrieved: Sequence[RetrievedChunk]) -> Answer:
        relevant = [r for r in retrieved if r.score >= self.min_score]
        if not relevant:
            return Answer(
                text=insufficient_evidence_message(),
                citations=[],
                retrieved=list(retrieved),
                disclaimer=default_disclaimer(),
            )

        citations: list[Citation] = []
        lines: list[str] = []
        lines.append("Según las fuentes recuperadas, estos son los puntos relevantes:")
        for item in relevant:
            chunk = item.chunk
            citation = Citation(
                source=chunk.source,
                work=chunk.work,
                reference=chunk.reference,
                location_id=chunk.location_id,
                excerpt=_excerpt(chunk.text),
                chunk_id=chunk.id,
            )
            citations.append(citation)
            lines.append(f"- {citation.label()} {_excerpt(chunk.text, 220)}")

        lines.append(
            "Esta síntesis es informativa y debe leerse en su contexto; "
            "para un caso concreto conviene buscar acompañamiento pastoral."
        )
        return Answer(
            text="\n".join(lines),
            citations=citations,
            retrieved=list(retrieved),
            disclaimer=default_disclaimer(),
        )
