from __future__ import annotations

import argparse
import json
from pathlib import Path

from rag_catholic.domain.models import Query, Source
from rag_catholic.generation.generator import TemplateAnswerGenerator
from rag_catholic.ingestion.loader import load_document
from rag_catholic.retrieval.embedder import HashingEmbedder
from rag_catholic.retrieval.vector_store import JsonVectorStore
from rag_catholic.service import RagService


def _build_service(index_path: str, dim: int = 256) -> RagService:
    store = (
        JsonVectorStore(index_path) if Path(index_path).exists() else JsonVectorStore(index_path)
    )
    # Ensure path is set for new stores so save() works.
    if store.path is None:
        store.path = Path(index_path)
    embedder = HashingEmbedder(dim=dim)
    generator = TemplateAnswerGenerator()
    return RagService(store=store, embedder=embedder, generator=generator)


def cmd_ingest(args: argparse.Namespace) -> int:
    service = _build_service(args.index, dim=args.dim)
    docs = []
    for p in args.paths:
        docs.append(load_document(p))
    count = service.ingest_documents(docs)
    # Persist
    store = service.store
    if isinstance(store, JsonVectorStore):
        store.save(args.index)
    print(
        json.dumps(
            {"ingested_chunks": count, "index": args.index, "documents": len(docs)},
            ensure_ascii=False,
        )
    )
    return 0


def _parse_sources(values: list[str] | None) -> list[Source] | None:
    if not values:
        return None
    return [Source(v) for v in values]


def _print_search(results) -> None:
    for i, item in enumerate(results, start=1):
        c = item.chunk
        print(
            f"[{i}] score={item.score:.4f} {c.source.value} {c.work} "
            f"{c.reference} ({c.location_id})"
        )
        print(f"    {' '.join(c.text.split())[:300]}")


def cmd_search(args: argparse.Namespace) -> int:
    service = _build_service(args.index, dim=args.dim)
    q = Query(
        question=args.question, sources=_parse_sources(args.source), mode="search", top_k=args.top_k
    )
    results = service.search(q)
    _print_search(results)
    return 0


def cmd_ask(args: argparse.Namespace) -> int:
    service = _build_service(args.index, dim=args.dim)
    q = Query(
        question=args.question, sources=_parse_sources(args.source), mode="answer", top_k=args.top_k
    )
    ans = service.ask(q)
    print(ans.text)
    print("\n---")
    print("Citas:")
    for c in ans.citations:
        print(f"- {c.label()} ({c.location_id})")
    print("\nDisclaimer:")
    print(ans.disclaimer)
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="rag-catholic", description="RAG trazable sobre CIC, DSI y CDC (demo local)."
    )
    p.add_argument("--index", default=".index/corpus.json", help="Ruta del índice JSON local")
    p.add_argument("--dim", type=int, default=256, help="Dimensión del embedder local (demo)")
    sub = p.add_subparsers(dest="command", required=True)

    p_ing = sub.add_parser("ingest", help="Ingerir documentos (md/txt con frontmatter)")
    p_ing.add_argument("paths", nargs="+", help="Rutas de documentos")
    p_ing.set_defaults(func=cmd_ingest)

    p_search = sub.add_parser("search", help="Buscar pasajes relevantes")
    p_search.add_argument("question", help="Consulta")
    p_search.add_argument(
        "--source",
        action="append",
        choices=[s.value for s in Source],
        help="Filtrar por fuente (repetible)",
    )
    p_search.add_argument("--top-k", type=int, default=5)
    p_search.set_defaults(func=cmd_search)

    p_ask = sub.add_parser("ask", help="Responder con citas (generador de plantilla local)")
    p_ask.add_argument("question", help="Pregunta")
    p_ask.add_argument(
        "--source",
        action="append",
        choices=[s.value for s in Source],
        help="Filtrar por fuente (repetible)",
    )
    p_ask.add_argument("--top-k", type=int, default=5)
    p_ask.set_defaults(func=cmd_ask)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
