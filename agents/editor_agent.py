"""Editor agent: critiques the draft, then produces an improved revision."""
from __future__ import annotations

from .base import chat

CRITIQUE_SYSTEM = """You are an Editor/QA agent. Review the report draft for:
- Accuracy: claims must match the verified facts; flag unsupported claims.
- Citation completeness: every claim needs its [n] marker; markers must exist
  in the registry.
- Clarity and structure: tighten prose, fix flow, remove repetition.
- Tone: professional, direct.

Output two sections:
## Notes
Bullet list of issues found (empty if none).
## Revised Draft
The full corrected draft in markdown."""


def edit(draft: str, analysis: str, citations: list[dict]) -> tuple[str, str]:
    """Returns (revised_draft, notes)."""
    registry = "\n".join(f"[{c['n']}] {c['title']} — {c['url']}" for c in citations)
    user = (
        f"VERIFIED FACTS:\n{analysis}\n\nCITATION REGISTRY:\n{registry}\n\n"
        f"DRAFT:\n{draft}"
    )
    text = chat(CRITIQUE_SYSTEM, user, max_tokens=8000)

    notes, revised = "", text
    if "## Revised Draft" in text:
        head, _, revised = text.partition("## Revised Draft")
        notes = head.replace("## Notes", "").strip()
        revised = revised.strip()
    return revised, notes
