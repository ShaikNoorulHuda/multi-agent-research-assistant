"""Writing agent: drafts the full report from the outline."""
from __future__ import annotations

from .base import chat

SYSTEM = """You are a Writing agent. Draft a complete, professional research report from
the outline and verified facts. Rules:

- Follow the outline's structure and narrative arc.
- Every factual claim carries an inline citation marker [n] mapped to the
  citation registry provided.
- Acknowledge contradictions honestly where the outline flags them.
- Executive summary first, then sections, no fluff, business-analyst tone.
- Output markdown only."""


def write(outline: str, analysis: str, citations: list[dict], topic: str) -> str:
    registry = "\n".join(f"[{c['n']}] {c['title']} — {c['url']}" for c in citations)
    user = (
        f"TOPIC: {topic}\n\nOUTLINE:\n{outline}\n\nVERIFIED FACTS:\n{analysis}\n\n"
        f"CITATION REGISTRY:\n{registry}\n\nWrite the full report draft."
    )
    return chat(SYSTEM, user, max_tokens=8000)
