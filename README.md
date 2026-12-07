# RAG Católico (Moral)

[![CI](https://github.com/raulsanzmontrull/RAG_Catholic/actions/workflows/ci.yml/badge.svg)](https://github.com/raulsanzmontrull/RAG_Catholic/actions/workflows/ci.yml)

Proyecto de RAG (Retrieval-Augmented Generation) para responder preguntas de **moral católica** apoyándose exclusivamente en tres fuentes documentales:

- **Catecismo de la Iglesia Católica (CIC)**
- **Doctrina Social de la Iglesia (DSI)** (compendio y documentos relevantes)
- **Código de Derecho Canónico (CICan / CDC)**

El objetivo es ofrecer respuestas trazables, con citas a los pasajes fuente, siguiendo un enfoque de **Spec-Driven Development** y **TDD**.

> **Aviso importante**: Este sistema es una herramienta informativa y pastoral de apoyo. No sustituye el discernimiento personal, la dirección espiritual ni el sacramento de la confesión.

## Enfoque de trabajo

- **Spec-Driven Development**: la especificación en `docs/spec.md` es la fuente de verdad. Cualquier cambio funcional empieza por actualizar la spec.
- **TDD (Test-Driven Development)**: los tests definen el comportamiento esperado antes de implementar. El ciclo es *Rojo → Verde → Refactor*.

## Estructura

```
.
├── docs/
│   ├── spec.md           # Especificación funcional y no funcional (fuente de verdad)
│   ├── architecture.md   # Diseño técnico y decisiones
│   └── plan.md           # Plan de iteraciones TDD
├── corpus_demo/          # Corpus de ejemplo (pequeño, para probar el flujo)
├── src/
│   └── rag_catholic/     # Código fuente
├── tests/                # Tests (pytest)
├── pyproject.toml
└── README.md
```

## Requisitos

- Python 3.11+

## Instalación (desarrollo)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check .
ruff format --check .
```

## Cómo usarlo (demo local)

La versión actual incluye una **CLI local de demostración** con:
- índice JSON local (persistente en archivo),
- embedder local determinista (sin servicios externos),
- generador de respuesta por plantilla (sin LLM), pero con **citas trazables**.

Esto permite probar el flujo completo *ingesta → búsqueda → respuesta* mientras se incorporan adaptadores reales (embeddings/LLM/vector store) en iteraciones siguientes.

### 1) Ingerir documentos

```bash
.venv/bin/python -m rag_catholic --index .index/demo.json ingest \
  corpus_demo/cic_demo.md \
  corpus_demo/cdc_demo.md \
  corpus_demo/dsi_demo.md
```

Salida esperada (ejemplo):

```json
{"ingested_chunks": 7, "index": ".index/demo.json", "documents": 3}
```

### 2) Buscar pasajes (modo retrieval)

```bash
.venv/bin/python -m rag_catholic --index .index/demo.json search \
  "calumnia reputación del prójimo" --source CIC --top-k 2
```

Salida esperada (ejemplo):

```text
[1] score=0.1804 CIC Catecismo de la Iglesia Católica (extracto demo) 2479 (CIC:...:2479)
    2479 La maledicencia y la calumnia destruyen la reputación...
[2] score=0.1656 CIC Catecismo de la Iglesia Católica (extracto demo) 2477 (CIC:...:2477)
    2477 El respeto de la reputación y del honor de las personas...
```

### 3) Hacer una pregunta (modo answer)

```bash
.venv/bin/python -m rag_catholic --index .index/demo.json ask \
  "¿Qué dice la Iglesia sobre la calumnia y el juicio temerario?" \
  --source CIC --top-k 2
```

Salida esperada (ejemplo):

```text
Según las fuentes recuperadas, estos son los puntos relevantes:
- [CIC §2479] 2479 La maledicencia y la calumnia destruyen la reputación...
- [CIC §2477] 2477 El respeto de la reputación y del honor de las personas...
Esta síntesis es informativa...

---
Citas:
- [CIC §2479] (CIC:CATECISMO-DE-LA-IGLESIA-CATOLICA-EXTRACTO-DEMO:2479)
- [CIC §2477] (CIC:CATECISMO-DE-LA-IGLESIA-CATOLICA-EXTRACTO-DEMO:2477)

Disclaimer:
Aviso: Esta respuesta es orientativa y se basa en las fuentes citadas...
```

## Formato del corpus (v1)

Los documentos se ingieren como `.md` o `.txt` con metadatos obligatorios (frontmatter):

```md
---
source: CIC   # CIC | DSI | CDC
work: Catecismo de la Iglesia Católica
---
2357 Texto del párrafo...

2358 Otro párrafo...
```

Reglas:
- `source` y `work` son obligatorios.
- El chunking intenta preservar la **unidad de referencia** (párrafo/canon/número).
- La ingesta es idempotente (mismo contenido → no duplica chunks).

## Uso como librería (Python)

```python
from rag_catholic.domain.models import Query, Source
from rag_catholic.generation.generator import TemplateAnswerGenerator
from rag_catholic.ingestion.loader import load_document
from rag_catholic.retrieval.embedder import HashingEmbedder
from rag_catholic.retrieval.vector_store import JsonVectorStore
from rag_catholic.service import RagService

service = RagService(
    store=JsonVectorStore(".index/demo.json"),
    embedder=HashingEmbedder(dim=256),
    generator=TemplateAnswerGenerator(),
)

service.ingest_document(load_document("corpus_demo/cic_demo.md"))
answer = service.ask(Query(question="¿Qué es la calumnia?", sources=[Source.CIC], top_k=3))
print(answer.text)
print(answer.citations)
```

## Limitaciones actuales (importante)

- El **embedder** y el **generador** incluidos son de demo local (deterministas, sin modelo semántico/LLM). Sirven para validar el flujo y la trazabilidad, no para calidad semántica final.
- El corpus real (CIC/DSI/CDC completo) **no se incluye** por tamaño/licencia; debes cargar textos con procedencia/licencia compatible (ver `docs/spec.md`, R5).
- La respuesta del modo `answer` en esta demo es extractiva/plantilla; la política de redacción fina con LLM se añadirá como adaptador manteniendo la validación de citas.

## Próximos pasos recomendados

1. Añadir adaptadores reales (embeddings + LLM + vector store persistente) bajo interfaces existentes.
2. Cargar corpus real con metadatos de licencia/procedencia.
3. Ajustar chunkers al formato real de cada fuente.
4. Añadir evaluación de calidad (preguntas doradas) y más tests de aceptación.
