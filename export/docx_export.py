"""Export the final report to a Word document."""
from __future__ import annotations

import re
from pathlib import Path


def export_docx(result: dict, path: str | Path) -> Path:
    from docx import Document

    doc = Document()
    doc.add_heading(result["title"], level=0)
    doc.add_paragraph(f"Topic: {result['topic']}")

    for line in result["report_md"].splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", stripped)
        if m:
            doc.add_heading(m.group(2), level=min(len(m.group(1)), 4))
        elif stripped.startswith(("- ", "* ")):
            doc.add_paragraph(stripped[2:], style="List Bullet")
        else:
            doc.add_paragraph(stripped)

    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(path))
    return path
