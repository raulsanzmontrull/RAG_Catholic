from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

from rag_catholic.domain.models import Chunk, Source


class VectorStore(Protocol):
    def upsert(self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]) -> None: ...

    def search(
        self,
        query_vector: Sequence[float],
        top_k: int,
        sources: list[Source] | None = None,
    ) -> list[tuple[Chunk, float]]: ...

    def __len__(self) -> int: ...


def _cosine_similarity(a: Sequence[float], b: Sequence[float]) -> float:
    if len(a) != len(b):
        raise ValueError("Vector dimensions must match")
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


@dataclass
class _Entry:
    chunk: Chunk
    vector: list[float]


class InMemoryVectorStore:
    """Simple in-memory vector store for tests and local runs.

    - Upsert by chunk id (idempotent).
    - Cosine similarity ranking.
    - Stable ordering: score desc, then source, then reference, then chunk id.
    """

    def __init__(self) -> None:
        self._entries: dict[str, _Entry] = {}

    def upsert(self, chunks: Sequence[Chunk], vectors: Sequence[Sequence[float]]) -> None:
        if len(chunks) != len(vectors):
            raise ValueError("chunks and vectors must have the same length")
        for chunk, vector in zip(chunks, vectors, strict=True):
            self._entries[chunk.id] = _Entry(chunk=chunk, vector=[float(v) for v in vector])

    def search(
        self,
        query_vector: Sequence[float],
        top_k: int,
        sources: list[Source] | None = None,
    ) -> list[tuple[Chunk, float]]:
        allowed = set(sources) if sources else None
        scored: list[tuple[Chunk, float]] = []
        for entry in self._entries.values():
            if allowed is not None and entry.chunk.source not in allowed:
                continue
            score = _cosine_similarity(query_vector, entry.vector)
            scored.append((entry.chunk, score))
        scored.sort(
            key=lambda item: (
                -item[1],
                item[0].source.value,
                item[0].work,
                item[0].reference,
                item[0].id,
            )
        )
        return scored[:top_k]

    def __len__(self) -> int:
        return len(self._entries)

    def items(self) -> list[tuple[Chunk, list[float]]]:
        return [(e.chunk, list(e.vector)) for e in self._entries.values()]


class JsonVectorStore(InMemoryVectorStore):
    """JSON-persisted vector store (local/demo use).

    Not optimized for large corpora; intended for small/medium indexes and
    transparent inspection. Can be replaced by a persistent adapter.
    """

    def __init__(self, path: str | Path | None = None):
        super().__init__()
        self.path = Path(path) if path else None
        if self.path and self.path.exists():
            self._load(self.path)

    def _load(self, path: Path) -> None:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data.get("entries", [])
        for item in entries:
            chunk_data = item["chunk"]
            chunk = Chunk(
                id=chunk_data["id"],
                document_id=chunk_data["document_id"],
                source=Source(chunk_data["source"]),
                work=chunk_data["work"],
                reference=chunk_data["reference"],
                location_id=chunk_data["location_id"],
                text=chunk_data["text"],
                position=chunk_data.get("position", 0),
                metadata=chunk_data.get("metadata", {}),
            )
            self._entries[chunk.id] = _Entry(chunk=chunk, vector=[float(v) for v in item["vector"]])

    def save(self, path: str | Path | None = None) -> None:
        target = Path(path) if path else self.path
        if not target:
            raise ValueError("No path provided for saving the index")
        target.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "format": "rag-catholic-json-index",
            "version": 1,
            "entries": [
                {
                    "chunk": {
                        **asdict(chunk),
                        "source": chunk.source.value,
                    },
                    "vector": vector,
                }
                for chunk, vector in self.items()
            ],
        }
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> JsonVectorStore:
        return cls(path)

    @classmethod
    def save_from_memory(cls, store: InMemoryVectorStore, path: str | Path) -> None:
        js = cls()
        for chunk, vector in store.items():
            js._entries[chunk.id] = _Entry(chunk=chunk, vector=list(vector))
        js.save(path)
