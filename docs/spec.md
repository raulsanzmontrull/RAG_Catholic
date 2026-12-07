# Especificación: RAG Católico para cuestiones de moral

**Estado**: Borrador v0.1 (fuente de verdad)  
**Última actualización**: 2026-12-06

Esta especificación define el comportamiento esperado del sistema. Cualquier cambio funcional debe reflejarse aquí **antes** de implementarse (Spec-Driven Development). Los tests se derivan de esta especificación (TDD).

## 1. Propósito

Construir un sistema RAG que responda preguntas sobre **moral católica** basándose exclusivamente en un corpus documental autorizado, devolviendo respuestas **trazables** mediante citas a los pasajes utilizados.

## 2. Fuentes canónicas del corpus (alcance v1)

El sistema solo puede citar y fundamentar respuestas en:

| ID | Fuente | Identificador de cita típico | Ejemplos |
|---|---|---|---|
| `CIC` | Catecismo de la Iglesia Católica | número de párrafo (§) | CIC §2357, §§2331-2336 |
| `DSI` | Doctrina Social de la Iglesia | documento + número | Compendio DSI §123; *Rerum Novarum* §1 |
| `CDC` | Código de Derecho Canónico | canon (c.) | c. 1398, cc. 1752-1753 |

### 2.1 Reglas sobre fuentes
- **R1.** Toda afirmación normativa o doctrinal en la respuesta debe estar respaldada por al menos una cita de las fuentes permitidas.
- **R2.** El sistema **no** debe inventar citas ni números de párrafo/canon inexistentes.
- **R3.** Si la evidencia recuperada es insuficiente o ambigua, el sistema debe declararlo explícitamente y limitar la respuesta a lo que las fuentes sostienen.
- **R4.** Fuentes externas (patrística, otros documentos magisteriales, opiniones) quedan **fuera de alcance v1**. Podrán considerarse en versiones futuras si se amplía el corpus y la spec.
- **R5.** El corpus debe ingerirse solo a partir de textos con derechos/licencia compatibles con su uso. La procedencia de cada documento se registra en metadatos.

## 3. Usuarios y casos de uso

- **U1 (usuario general)**: hace una pregunta moral y recibe una respuesta clara con referencias.
- **U2 (catequista/agente pastoral)**: necesita localizar los pasajes relevantes sobre un tema.
- **U3 (mantenedor)**: ingiere/actualiza documentos del corpus y verifica la indexación.

Casos de uso principales:
- **CU-1 Preguntar**: el usuario formula una pregunta en lenguaje natural y obtiene una respuesta con citas.
- **CU-2 Buscar pasajes**: el usuario busca por tema y obtiene los pasajes más relevantes (modo "solo recuperación").
- **CU-3 Ingerir corpus**: el mantenedor carga documentos y el sistema los fragmenta, indexa y almacena con metadatos.
- **CU-4 Filtrar por fuente**: el usuario limita la consulta a una o varias fuentes (p. ej. solo CDC).

## 4. Comportamiento funcional

### 4.1 Consulta (CU-1 / CU-2)

**Entrada**:
- `question` (string, obligatorio, no vacío).
- `sources` (lista opcional de IDs de fuente; por defecto: todas).
- `mode` (`"answer"` | `"search"`; por defecto `"answer"`).
- `top_k` (entero, por defecto 5, rango 1-20).

**Salida (modo `answer`)**:
- `answer`: texto de respuesta.
- `citations`: lista de citas estructuradas usadas en la respuesta (ver 4.3).
- `retrieved`: pasajes recuperados (con score y metadatos), para transparencia.
- `disclaimer`: aviso de carácter orientativo/no sacramental.

**Salida (modo `search`)**:
- `results`: lista ordenada de pasajes con metadatos y score.
- Sin `answer` generada.

### 4.2 Política de respuesta (modo `answer`)

- **P1. Trazabilidad**: cada punto clave incluye citas en línea en formato `[CIC §nnn]`, `[Compendio DSI §nnn]`, `[c. nnn]`.
- **P2. Fidelidad**: la respuesta parafrasea fielmente; cuando el matiz es delicado, incluye una cita textual breve (≤ 40 palabras) entre comillas.
- **P3. Tono**: respetuoso, claro, pastoral, no condenatorio. Distingue entre doctrina, disciplina canónica y consejo prudencial cuando corresponda.
- **P4. Límites**: no emite juicios sobre casos personales concretos; ante casos concretos, explica los principios relevantes y recomienda acudir a un sacerdote/confesor o asesor competente.
- **P5. Insuficiencia**: si no hay pasajes relevantes (score bajo / ninguno), responde: no se ha encontrado fundamento suficiente en el corpus indexado, sugiere reformular, y **no** especula.
- **P6. Conflicto aparente**: si los pasajes parecen tensionarse (p. ej. norma canónica y explicación catequética), expone la distinción y cita ambos.

### 4.3 Modelo de cita

Una cita estructurada contiene:
- `source`: `CIC` | `DSI` | `CDC`
- `work`: obra concreta (ej. "Catecismo de la Iglesia Católica", "Compendio de la DSI", "Rerum Novarum", "Código de Derecho Canónico")
- `reference`: referencia legible (ej. "§2357", "§123", "c. 1398")
- `location_id`: identificador canónico estable (ej. `CIC:2357`, `DSI:COMPENDIO:123`, `CDC:1398`)
- `excerpt`: extracto breve del pasaje
- `document_id` / `chunk_id`: trazabilidad interna

### 4.4 Ingesta e indexación (CU-3)

- El sistema acepta documentos en formato texto/markdown (v1). PDF/HTML se consideran extensiones posteriores.
- Cada documento se fragmenta en **pasajes** con metadatos obligatorios: `source`, `work`, `reference`, `location_id`, `path`, `ingested_at`.
- La fragmentación debe preservar la unidad de referencia (un párrafo del CIC / un canon / un número del compendio) como unidad primaria de chunk.
- La ingesta es idempotente: reingestar el mismo documento (mismo contenido) no duplica chunks.
- Se puede reconstruir el índice desde cero a partir del corpus fuente.

### 4.5 Filtrado (CU-4)

- El parámetro `sources` restringe recuperación e indexado consultado a las fuentes indicadas.
- Si `sources` contiene un ID desconocido, el sistema devuelve un error de validación (no ignora silenciosamente).

## 5. Requisitos no funcionales

- **RNF-1 (Trazabilidad)**: toda respuesta se puede auditar hasta el chunk exacto.
- **RNF-2 (Determinismo de recuperación)**: dada la misma consulta, corpus e índice, el orden de resultados es estable.
- **RNF-3 (Privacidad)**: las consultas no se registran con datos personales; los logs evitan incluir el texto completo por defecto (configurable).
- **RNF-4 (Portabilidad)**: núcleo en Python 3.11+, sin dependencia obligatoria de un proveedor LLM concreto (interfaz abstracta).
- **RNF-5 (Testabilidad)**: la lógica de dominio (chunking, citas, filtrado, políticas) es testeable sin servicios externos; los adaptadores LLM/embedding/vector store se mockean.
- **RNF-6 (Idioma)**: v1 soporta consultas en español; el corpus base es español (extensible).

## 6. Arquitectura lógica (resumen)

```
Pregunta -> Validador -> Retriever (vector store + filtros) -> Constructor de contexto
        -> Generador (LLM con prompt de política) -> Respuesta + citas
```

Componentes (interfaces): `DocumentLoader`, `Chunker`, `Embedder`, `VectorStore`, `Retriever`, `AnswerGenerator`, `CitationFormatter`.

## 7. Fuera de alcance (v1)

- Aplicación UI web/móvil (se expondrá como biblioteca/CLI primero).
- Juicio de casos personales o consejo legal/canónico vinculante.
- Corpus más allá de CIC, DSI, CDC.
- OCR de PDFs escaneados.
- Multilingüe completo.

## 8. Criterios de aceptación (v1)

- **CA-1**: Ante una pregunta cubierta por el corpus, el modo `answer` devuelve texto con ≥1 cita válida y los pasajes recuperados.
- **CA-2**: Ante una pregunta sin soporte en el corpus, el sistema declara insuficiencia y no inventa citas.
- **CA-3**: El modo `search` devuelve pasajes ordenados con metadatos completos (`source`, `work`, `reference`, `location_id`).
- **CA-4**: El filtro `sources=["CDC"]` excluye resultados de CIC/DSI.
- **CA-5**: La ingesta del mismo contenido dos veces no crea duplicados.
- **CA-6**: Un chunk del CIC conserva el número de párrafo como `reference` y `location_id` estable.
- **CA-7**: La suite de tests automatizada (pytest) valida la lógica de dominio y pasa en CI/local.

## 9. Riesgos y notas

- **Derechos de autor/licencias**: verificar que los textos usados (especialmente traducciones) permitan el uso previsto. Registrar procedencia.
- **Alucinación del LLM**: mitigada por prompt restrictivo, citas obligatorias y validación de citas contra el conjunto recuperado.
- **Actualizaciones del magisterio**: el corpus debe versionarse; las respuestas dependen de la versión indexada.
- **Sensibilidad pastoral**: las respuestas tocan temas delicados; priorizar exactitud, respeto y remisión a acompañamiento humano.

## 10. Trazabilidad spec → tests

| Requisito | Test(s) esperado(s) |
|---|---|
| R1, P1 | `test_answer_includes_citations`, `test_format_citation_*` |
| R2 | `test_citations_must_reference_retrieved_chunks` |
| R3, P5 | `test_answer_insufficient_evidence` |
| R5 | `test_document_metadata_required` |
| CU-4 | `test_filter_by_source`, `test_invalid_source_raises` |
| 4.4 idempotencia | `test_ingest_is_idempotent` |
| 4.4 unidad de referencia | `test_chunker_preserves_reference` |
| CA-1..CA-6 | suite de aceptación en `tests/` |
