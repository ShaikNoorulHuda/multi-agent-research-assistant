"""Analysis agent: extracts facts, checks consistency, flags contradictions."""
from __future__ import annotations

from .base import chat

SYSTEM = """You are an Analysis agent. You receive raw research findings from multiple
sub-questions. Your job:

1. Extract the key verifiable facts (with their source URLs).
2. Cross-check facts across sub-questions; flag any contradictions or
   inconsistencies between sources explicitly under a "## Contradictions" heading.
3. Rate confidence per fact: HIGH (multiple independent sources), MEDIUM (single
   reputable source), LOW (single weak source or dated).

Output markdown with sections: ## Verified Facts, ## Contradictions, ## Gaps
(questions the research did not answer). Keep source URLs attached to each fact."""


def analyze(research_results: list[dict], topic: str) -> str:
    parts = [f"TOPIC: {topic}"]
    for r in research_results:
        parts.append(f"\n=== SUB-QUESTION: {r['question']} ===\n{r['findings']}")
    return chat(SYSTEM, "\n".join(parts), max_tokens=6000)
