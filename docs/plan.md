# Plan de desarrollo (TDD)

Ciclo por iteración: **escribir test (rojo) -> implementar mínimo (verde) -> refactor**.  
Cada iteración referencia requisitos de `docs/spec.md`.

## Iteración 0 — Esqueleto y dominio
- [x] Crear estructura del proyecto y tooling (pytest, ruff).
- [x] Definir modelos de dominio (`Source`, `Document`, `Chunk`, `Citation`, `Query`, `Answer`).
- [x] Tests: validación de `Query` (pregunta vacía, top_k fuera de rango, source inválida).

**Spec**: 4.1, 4.5.

## Iteración 1 — Citas y políticas
- [x] Formateo de citas en línea (`[CIC §n]`, `[c. n]`, `[Compendio DSI §n]`).
- [x] Validación: solo se aceptan citas cuyo `location_id` está en los chunks recuperados.
- [x] Disclaimer estándar.

**Spec**: R1, R2, P1, 4.3.  
**Tests**: `test_format_citation_*`, `test_citation_must_be_grounded`.

## Iteración 2 — Chunking por fuente
- [x] Chunker para CIC (por número de párrafo).
- [x] Chunker para CDC (por canon).
- [x] Chunker para DSI (por número de apartado).
- [x] `location_id` estable y determinista.

**Spec**: 4.4, CA-6.  
**Tests**: `test_chunker_cic_preserves_paragraph`, `test_chunker_cdc_preserves_canon`, `test_chunker_dsi_preserves_reference`, `test_location_id_stable`.

## Iteración 3 — Ingesta idempotente
- [x] Loader de texto/markdown con metadatos obligatorios.
- [x] Pipeline de ingesta (load -> chunk -> embed -> upsert).
- [x] Idempotencia por `chunk_id` determinista.

**Spec**: 4.4, R5, CA-5.  
**Tests**: `test_ingest_requires_metadata`, `test_ingest_is_idempotent`.

## Iteración 4 — Recuperación y filtrado
- [x] VectorStore en memoria (cosine similarity) para tests.
- [x] Retriever con filtro por `sources` y ranking estable.
- [x] Error de validación ante fuente desconocida.

**Spec**: 4.5, RNF-2, CA-3, CA-4.  
**Tests**: `test_filter_by_source`, `test_invalid_source_raises`, `test_retrieval_order_stable`.

## Iteración 5 — Servicio de pregunta/respuesta
- [x] `search()` (modo search) devuelve pasajes con metadatos.
- [x] `ask()` (modo answer) con generador determinista de plantilla.
- [x] Caso de insuficiencia de evidencia.

**Spec**: 4.1, 4.2, P5, CA-1, CA-2.  
**Tests**: `test_search_returns_passages`, `test_answer_includes_citations`, `test_answer_insufficient_evidence`.

## Iteración 6 — Adaptadores reales (opt-in)
- [x] Adaptador de embeddings local determinista (demo, sin servicio externo).
- [x] Adaptador de vector store persistente JSON (demo local).
- [ ] Adaptador LLM con prompt de política (pendiente).
- [ ] Embeddings semánticos reales (pendiente).
- [ ] Tests de contrato + tests de integración marcados.

**Spec**: RNF-4, RNF-5.

## Iteración 7 — CLI y corpus
- [x] CLI: `ingest`, `ask`, `search`.
- [x] Guía básica de preparación del corpus y licencias (README/spec).
- [x] Corpus demo y ejemplo de ejecución manual.
- [ ] Evaluación con corpus real autorizado y preguntas doradas.

**Spec**: CU-1..CU-4.

## Definición de Hecho (por iteración)

- Spec actualizada si el comportamiento cambia.
- Tests nuevos/actualizados cubren el criterio de aceptación.
- `pytest` pasa en local.
- Sin dependencias externas en tests unitarios.
