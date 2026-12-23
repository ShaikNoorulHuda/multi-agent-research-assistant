"""Offline unit tests — no API calls."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from orchestrator.research_pipeline import build_citation_registry, finalize_citations
from export.pptx_export import _sections


def test_citation_registry_dedupes_and_numbers():
    results = [
        {"question": "q1", "sources": [
            {"title": "A", "url": "https://a.com"},
            {"title": "B", "url": "https://b.com"},
        ]},
        {"question": "q2", "sources": [
            {"title": "A dup", "url": "https://a.com"},
            {"title": "C", "url": "https://c.com"},
        ]},
    ]
    reg = build_citation_registry(results)
    assert [c["n"] for c in reg] == [1, 2, 3]
    assert [c["url"] for c in reg] == ["https://a.com", "https://b.com", "https://c.com"]
    assert reg[2]["sub_question"] == "q2"


REGISTRY = [
    {"n": 1, "title": "A", "url": "https://a.com"},
    {"n": 2, "title": "B", "url": "https://b.com"},
    {"n": 3, "title": "C", "url": "https://c.com"},
]


def test_finalize_citations_rebuilds_sources_from_registry():
    md = (
        "# Report\n\nRevenue grew [3]. Margins fell [1, 9]. Debt rose [7].\n\n"
        "## References\n\n1. Made-up list: <https://wrong.example/>\n"
    )
    out, invalid = finalize_citations(md, REGISTRY)
    assert invalid == [7, 9]
    assert "Revenue grew [3]." in out
    assert "Margins fell [1]." in out
    assert "Debt rose." in out
    assert "wrong.example" not in out and "## References" not in out
    sources = out.split("## Sources\n", 1)[1]
    assert "[1] A — https://a.com" in sources and "[3] C — https://c.com" in sources
    assert "https://b.com" not in sources  # registry entry never cited


def test_finalize_citations_ranges_and_links_and_no_markers():
    out, invalid = finalize_citations("See [1-2] and [docs](https://x.y) and [3](https://z).", REGISTRY)
    assert invalid == [] and "See [1, 2]" in out and "[docs](https://x.y)" in out and "[3](https://z)" in out
    out, invalid = finalize_citations("No citations at all.", REGISTRY)
    assert "## Sources consulted" in out and "https://c.com" in out


def test_finalize_citations_keeps_sections_named_like_sources():
    md = "## Sources of Revenue\nSales [2].\n\n## Sources\n- junk"
    out, _ = finalize_citations(md, REGISTRY)
    assert "## Sources of Revenue" in out and "junk" not in out


def test_pptx_sections_parse_headings_and_bullets():
    md = "# Title\n## One\n- a\n- b\n## Two\nSome prose sentence. More text."
    secs = _sections(md)
    assert secs[0][0] == "One" and secs[0][1] == ["a", "b"]
    assert secs[1][0] == "Two" and secs[1][1][0].startswith("Some prose")


def test_citations_db_roundtrip(tmp_path, monkeypatch):
    from storage import citations_db
    monkeypatch.setattr(citations_db, "DB_PATH", tmp_path / "t.db")
    run_id = citations_db.create_run("test topic")
    citations_db.save_citations(run_id, [{"n": 1, "title": "T", "url": "https://x.com", "sub_question": "q"}])
    citations_db.save_report(run_id, "Title", "# Report")
    run = citations_db.get_run(run_id)
    assert run["title"] == "Title"
    assert run["citations"][0]["url"] == "https://x.com"
