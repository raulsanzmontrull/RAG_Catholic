import pytest

from rag_catholic.domain.models import Source
from rag_catholic.ingestion.loader import load_document


def test_load_markdown_with_frontmatter(tmp_path):
    p = tmp_path / "cic.md"
    p.write_text(
        """---
source: CIC
work: Catecismo de la Iglesia Católica
---
2357 Texto de ejemplo.

2358 Otro texto.
""",
        encoding="utf-8",
    )
    doc = load_document(p)
    assert doc.source == Source.CIC
    assert doc.work == "Catecismo de la Iglesia Católica"
    assert "2357" in doc.content
    assert doc.path == str(p)


def test_load_markdown_requires_source_and_work(tmp_path):
    p = tmp_path / "bad.md"
    p.write_text("---\nsource: CIC\n---\ntexto\n", encoding="utf-8")
    with pytest.raises(ValueError, match="work"):
        load_document(p)
