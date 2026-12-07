from rag_catholic.cli import main


def test_cli_ingest_and_search(tmp_path, capsys):
    doc = tmp_path / "cic.md"
    doc.write_text(
        """---
source: CIC
work: Catecismo (DEMO)
---
2477 La calumnia daña la reputación de la persona.

2478 El juicio temerario debe evitarse.
""",
        encoding="utf-8",
    )
    index = tmp_path / "index.json"

    rc = main(["--index", str(index), "ingest", str(doc)])
    assert rc == 0
    out = capsys.readouterr().out
    assert '"ingested_chunks": 2' in out

    rc = main(["--index", str(index), "search", "calumnia reputación", "--source", "CIC"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "CIC" in out
    assert "2477" in out


def test_cli_ask_returns_citations_and_disclaimer(tmp_path, capsys):
    doc = tmp_path / "cic.md"
    doc.write_text(
        """---
source: CIC
work: Catecismo (DEMO)
---
2477 La calumnia daña la reputación de la persona.

2478 El juicio temerario debe evitarse.
""",
        encoding="utf-8",
    )
    index = tmp_path / "index.json"

    rc = main(["--index", str(index), "ingest", str(doc)])
    assert rc == 0
    capsys.readouterr()

    rc = main(["--index", str(index), "ask", "calumnia reputación", "--source", "CIC"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "Citas:" in out
    assert "[CIC" in out
    assert "Aviso" in out
    assert "2477" in out
