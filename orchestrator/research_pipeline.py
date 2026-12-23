"""End-to-end research pipeline.

Coordinator -> Research (per sub-question) -> Analysis -> Synthesis
-> Writing -> Editor -> Coordinator (final compile).

CLI:  python -m orchestrator.research_pipeline "your topic here"
"""
from __future__ import annotations

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Callable

from agents import analysis_agent, coordinator_agent, editor_agent, research_agent
from agents import synthesis_agent, writing_agent
from storage import citations_db

ProgressFn = Callable[[str, str], None]  # (stage, detail)


def _noop(stage: str, detail: str) -> None:
    print(f"[{stage}] {detail}", flush=True)


def build_citation_registry(research_results: list[dict]) -> list[dict]:
    registry: list[dict] = []
    seen: set[str] = set()
    n = 1
    for r in research_results:
        for s in r["sources"]:
            if s["url"] in seen:
                continue
            seen.add(s["url"])
            registry.append(
                {"n": n, "title": s["title"], "url": s["url"], "sub_question": r["question"]}
            )
            n += 1
    return registry


# [3], [1, 4], [2-5] - but not a markdown link label like [1](https://...)
_MARKER = re.compile(r"\[(\d+(?:\s*[,\-–]\s*\d+)*)\](?!\()")
_SOURCES_HEADING = re.compile(
    r"^(?:#{1,6}\s*|\*\*)(?:sources|references|bibliography|citations|works cited)"
    r"\s*:?\s*(?:\*\*)?\s*:?\s*$",
    re.IGNORECASE | re.MULTILINE,
)


def _expand_marker(group: str) -> list[int]:
    nums: list[int] = []
    for part in re.split(r"\s*,\s*", group.strip()):
        bounds = re.split(r"\s*[\-–]\s*", part)
        if len(bounds) == 2 and 0 <= int(bounds[1]) - int(bounds[0]) <= 50:
            nums.extend(range(int(bounds[0]), int(bounds[1]) + 1))
        else:
            nums.extend(int(b) for b in bounds)
    return nums


def finalize_citations(report_md: str, citations: list[dict]) -> tuple[str, list[int]]:
    """Make the report's citations match the registry.

    The model writes inline [n] markers and often its own source list, which can
    renumber or invent sources. Markers that are not in the registry are removed,
    any model-written source list is dropped, and a Sources section is rebuilt from
    the registry entries the report actually cites. Returns (report, invalid_ns).
    """
    by_n = {c["n"]: c for c in citations}
    headings = list(_SOURCES_HEADING.finditer(report_md))
    body = report_md[: headings[-1].start()] if headings else report_md

    cited: list[int] = []
    invalid: set[int] = set()

    def _check(match: re.Match) -> str:
        nums = _expand_marker(match.group(1))
        valid = [n for n in nums if n in by_n]
        invalid.update(n for n in nums if n not in by_n)
        cited.extend(n for n in valid if n not in cited)
        return f"[{', '.join(map(str, valid))}]" if valid else "\x00"

    body = _MARKER.sub(_check, body)
    body = re.sub(r"[ \t]*\x00", "", body).rstrip()

    if cited:
        lines = [f"[{n}] {by_n[n]['title']} — {by_n[n]['url']}" for n in sorted(cited)]
        heading = "## Sources"
    else:
        lines = [f"[{c['n']}] {c['title']} — {c['url']}" for c in citations]
        heading = "## Sources consulted"
    if lines:
        body += f"\n\n{heading}\n\n" + "\n".join(f"- {line}" for line in lines) + "\n"
    return body, sorted(invalid)


def run_pipeline(topic: str, progress: ProgressFn = _noop) -> dict:
    run_id = citations_db.create_run(topic)

    progress("coordinator", "Decomposing topic into sub-questions")
    plan = coordinator_agent.decompose(topic)
    questions = [q["question"] for q in plan["sub_questions"]]
    progress("coordinator", f"{len(questions)} sub-questions: " + "; ".join(questions))

    progress("research", f"Researching {len(questions)} sub-questions in parallel")
    with ThreadPoolExecutor(max_workers=3) as pool:
        research_results = list(pool.map(lambda q: research_agent.research(q, topic), questions))
    total_sources = sum(len(r["sources"]) for r in research_results)
    progress("research", f"Collected {total_sources} sources")

    citations = build_citation_registry(research_results)
    citations_db.save_citations(run_id, citations)

    progress("analysis", "Extracting facts, checking contradictions")
    analysis = analysis_agent.analyze(research_results, topic)

    progress("synthesis", "Building thematic outline")
    outline = synthesis_agent.synthesize(analysis, topic)

    progress("writing", "Drafting report")
    draft = writing_agent.write(outline, analysis, citations, topic)

    progress("editor", "Reviewing and revising draft")
    revised, notes = editor_agent.edit(draft, analysis, citations)

    progress("compile", "Compiling final report")
    final = coordinator_agent.compile_final(revised, notes, citations)
    final, invalid = finalize_citations(final, citations)
    if invalid:
        progress("compile", f"Removed citation markers not in the registry: {invalid}")
        notes += f"\n- Removed citation markers not in the registry: {invalid}"

    citations_db.save_report(run_id, plan["title"], final)
    progress("done", f"Run {run_id} complete")

    return {
        "run_id": run_id,
        "title": plan["title"],
        "topic": topic,
        "report_md": final,
        "citations": citations,
        "editor_notes": notes,
        "analysis": analysis,
        "outline": outline,
    }


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python -m orchestrator.research_pipeline "research topic"')
        sys.exit(1)
    topic = " ".join(sys.argv[1:])
    result = run_pipeline(topic)

    out = Path("reports")
    out.mkdir(exist_ok=True)
    md_path = out / f"run_{result['run_id']}.md"
    md_path.write_text(result["report_md"], encoding="utf-8")
    print(f"\nReport saved: {md_path}")

    try:
        from export.docx_export import export_docx
        from export.pptx_export import export_pptx

        export_docx(result, out / f"run_{result['run_id']}.docx")
        export_pptx(result, out / f"run_{result['run_id']}.pptx")
        print("DOCX + PPTX exported.")
    except ImportError:
        print("python-docx / python-pptx not installed; skipped office exports.")


if __name__ == "__main__":
    main()
