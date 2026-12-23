"""Synthesis agent: organizes verified findings into a structured outline."""
from __future__ import annotations

from .base import chat

SYSTEM = """You are a Synthesis agent. From the analyzed, fact-checked findings, build a
thematic report outline. Group by theme (not by sub-question). For each section:
heading, key points to cover, and which facts/sources support them. Include a
suggested narrative arc: what the executive summary should claim, and how sections
build the argument. Note contradictions the writer must acknowledge. Output markdown."""


def synthesize(analysis: str, topic: str) -> str:
    user = f"TOPIC: {topic}\n\nANALYZED FINDINGS:\n{analysis}"
    return chat(SYSTEM, user, max_tokens=4000)
