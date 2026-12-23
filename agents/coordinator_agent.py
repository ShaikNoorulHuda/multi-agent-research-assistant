"""Coordinator: decomposes the research topic and assembles the final report."""
from __future__ import annotations

from .base import chat, chat_json

DECOMPOSE_SYSTEM = """You are the Coordinator of a research team. Given a research topic,
break it into focused, independently researchable sub-questions that together
cover the topic comprehensively. 3-6 sub-questions. Each must be specific
enough to answer with web research."""

DECOMPOSE_SCHEMA = {
    "type": "object",
    "properties": {
        "title": {"type": "string", "description": "Working title for the report"},
        "sub_questions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "question": {"type": "string"},
                    "rationale": {"type": "string"},
                },
                "required": ["id", "question", "rationale"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["title", "sub_questions"],
    "additionalProperties": False,
}

COMPILE_SYSTEM = """You are the Coordinator finalizing a research report. You receive the
edited draft and the editor's sign-off notes. Produce the final deliverable in clean
Markdown: title, executive summary, and body sections. Preserve the inline citation
markers [n] exactly as numbered in the citation registry, and only use numbers that
exist in it. Do not write a Sources/References section - it is generated from the
registry automatically."""


def decompose(topic: str) -> dict:
    """Returns {"title": ..., "sub_questions": [{id, question, rationale}, ...]}"""
    return chat_json(DECOMPOSE_SYSTEM, f"Research topic: {topic}", DECOMPOSE_SCHEMA)


def compile_final(draft: str, editor_notes: str, citations: list[dict]) -> str:
    cites = "\n".join(f"[{c['n']}] {c['title']} — {c['url']}" for c in citations)
    user = (
        f"EDITED DRAFT:\n{draft}\n\nEDITOR NOTES:\n{editor_notes}\n\n"
        f"CITATION REGISTRY:\n{cites}\n\nProduce the final report."
    )
    return chat(COMPILE_SYSTEM, user, max_tokens=8000)
