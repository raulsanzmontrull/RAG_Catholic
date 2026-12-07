# Arquitectura (v1)

Diseño técnico alineado con `docs/spec.md`. La spec manda; este documento describe cómo se implementa.

## Principios

- **Dominio puro, adaptadores intercambiables**: la lógica de chunking, citas, filtrado y políticas vive en el núcleo sin dependencias de servicios externos.
- **Interfaces pequeñas**: cada componente externo (embeddings, vector store, LLM) se define como protocolo/ABC.
- **Trazabilidad primero**: cada chunk mantiene metadatos de origen suficientes para reconstruir una cita.

## Módulos

```
src/rag_catholic/
  __init__.py
  domain/
    models.py          # Document, Chunk, Citation, Query, Answer, Source
    policies.py        # Reglas de respuesta/citas (puras)
  ingestion/
    loader.py          # Carga de texto/markdown con metadatos (frontmatter)
    chunker.py         # Chunking por referencia (CIC/DSI/CDC)
  retrieval/
    embedder.py        # Embedder (protocolo) + HashingEmbedder local
    vector_store.py    # VectorStore (protocolo) + memoria/JSON
    retriever.py       # Recuperación con filtros y ranking estable
  generation/
    generator.py       # AnswerGenerator (protocolo) + generador determinista
  service.py           # Fachada: ask() / search() / ingest()
  cli.py               # CLI: ingest / search / ask
```

## Modelos de dominio

- `Source` (Enum): `CIC`, `DSI`, `CDC`.
- `Document`: `id`, `source`, `work`, `path`, `content`, `metadata`.
- `Chunk`: `id`, `document_id`, `source`, `work`, `reference`, `location_id`, `text`, `position`, `metadata`.
- `Citation`: `source`, `work`, `reference`, `location_id`, `excerpt`, `chunk_id`.
- `Query`: `question`, `sources?`, `mode`, `top_k`.
- `RetrievedChunk`: `chunk`, `score`.
- `Answer`: `text`, `citations[]`, `retrieved[]`, `disclaimer`.

## Decisiones clave

1. **Chunk por unidad de referencia**. Regex/heurísticas por fuente:
   - CIC: bloques que empiezan por número de párrafo (`123 ...` / `§ 123`).
   - CDC: bloques por canon (`Can. 123`, `c. 123`).
   - DSI: bloques por número de apartado dentro de la obra.
   Fallback: párrafos con referencia sintética estable + aviso en metadatos.
2. **`location_id` estable**: `{SOURCE}:{WORK_SLUG}:{REFERENCE_NORMALIZADA}` (ej. `CIC:CATECISMO:2357`, `CDC:CODIGO:1398`).
3. **Vector store en memoria para v1/tests**, más `JsonVectorStore` para persistencia local; la interfaz permite sustituir por FAISS/Chroma/pgvector.
4. **Generador intercambiable**: un `TemplateAnswerGenerator` determinista para tests y un adaptador LLM real detrás de la misma interfaz.
5. **Validación de citas**: el generador solo puede emitir citas cuyo `location_id` esté en el conjunto recuperado (R2).
6. **Idempotencia**: `chunk_id` determinista (hash de `document_id + location_id + text` normalizado); el store hace upsert por id.

## Flujo: ask(question)

1. Validar `Query` (question no vacía, sources válidas, top_k en rango).
2. `Retriever.retrieve(query)` -> embeddings + búsqueda + filtro por `sources`.
3. Si no hay resultados suficientes -> devolver respuesta de insuficiencia (P5).
4. Construir contexto con chunks recuperados.
5. `AnswerGenerator.generate(query, retrieved)` -> respuesta.
6. Validar citas contra recuperados (R2) y formatear.
7. Devolver `Answer` con disclaimer.

## Flujo: ingest(path)

1. `Loader.load(path)` -> `Document`(s) con metadatos.
2. `Chunker.chunk(document)` -> `Chunk[]` con `location_id` estable.
3. `Embedder.embed(chunks)` -> vectores.
4. `VectorStore.upsert(chunks, vectors)` (idempotente).

## Testing (TDD)

- **Unit**: modelos, chunkers por fuente, formateo/validación de citas, filtros, políticas.
- **Integración (in-memory)**: ingesta -> búsqueda -> respuesta con fake embedder/generator.
- **Contratos**: tests de interfaz para cualquier adaptador de VectorStore/Embedder.

Los tests no llaman a servicios externos. El adaptador LLM real se prueba con tests de contrato marcados como `integration` (opt-in).

## Extensiones futuras

- Adaptadores: FAISS/Chroma, OpenAI/Azure/local embeddings, LLM configurable.
- Loader PDF/HTML con preservación de referencias.
- API HTTP (FastAPI) sobre la fachada `service`.
- Versionado de corpus y respuestas con referencia a versión.
