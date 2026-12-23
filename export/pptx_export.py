"""Export a slide-style summary of the report to PowerPoint.

One title slide, one slide per top-level (##) section with its first bullets,
one sources slide.
"""
from __future__ import annotations

import re
from pathlib import Path

MAX_BULLETS_PER_SLIDE = 6


def _sections(report_md: str) -> list[tuple[str, list[str]]]:
    sections: list[tuple[str, list[str]]] = []
    current: tuple[str, list[str]] | None = None
    for line in report_md.splitlines():
        stripped = line.strip()
        m = re.match(r"^##\s+(.*)", stripped)
        if m:
            if current:
                sections.append(current)
            current = (m.group(1), [])
        elif current and stripped.startswith(("- ", "* ")):
            current[1].append(stripped[2:])
        elif current and stripped and not stripped.startswith("#") and len(current[1]) < MAX_BULLETS_PER_SLIDE:
            # promote first sentences of prose into bullets
            sentence = stripped.split(". ")[0]
            current[1].append(sentence)
    if current:
        sections.append(current)
    return sections


def export_pptx(result: dict, path: str | Path) -> Path:
    from pptx import Presentation

    prs = Presentation()

    title_slide = prs.slides.add_slide(prs.slide_layouts[0])
    title_slide.shapes.title.text = result["title"]
    title_slide.placeholders[1].text = f"Research brief — {result['topic']}"

    for heading, bullets in _sections(result["report_md"]):
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = heading
        body = slide.placeholders[1].text_frame
        for i, b in enumerate(bullets[:MAX_BULLETS_PER_SLIDE]):
            p = body.paragraphs[0] if i == 0 else body.add_paragraph()
            p.text = b

    src_slide = prs.slides.add_slide(prs.slide_layouts[1])
    src_slide.shapes.title.text = "Sources"
    body = src_slide.placeholders[1].text_frame
    for i, c in enumerate(result["citations"][:12]):
        p = body.paragraphs[0] if i == 0 else body.add_paragraph()
        p.text = f"[{c['n']}] {c['title']}"

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(path))
    return path
