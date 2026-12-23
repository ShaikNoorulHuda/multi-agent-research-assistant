"""Research agent: gathers sources per sub-question.

Anthropic provider -> server-side web search tool.
Open-source providers -> DuckDuckGo results injected into the prompt.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from retrieval.web_search import duckduckgo_search, web_search_tool

from .base import PROVIDER, anthropic_chat_with_tools, chat

SYSTEM = """You are a Research agent. Answer the assigned sub-question using the web
search results available to you. For every factual claim, note which source supports it.
Output format:

## Findings
- <finding> (SOURCE: <url>)

## Sources
- <title> | <url> | <one-line relevance note>

Be exhaustive on sources — downstream agents cross-check them. Do not editorialize."""


def research(question: str, topic: str) -> dict:
    """Returns {"question", "findings" (markdown), "sources": [{"title","url"}]}"""
    if PROVIDER == "anthropic":
        return _research_anthropic(question, topic)
    return _research_open(question, topic)


def _research_anthropic(question: str, topic: str) -> dict:
    user = f"Overall research topic: {topic}\n\nYour sub-question: {question}"
    response = anthropic_chat_with_tools(SYSTEM, user, tools=[web_search_tool()])

    sources: list[dict] = []
    seen: set[str] = set()
    for block in response.content:
        if block.type == "web_search_tool_result" and isinstance(block.content, list):
            for r in block.content:
                url = getattr(r, "url", None)
                if url and url not in seen:
                    seen.add(url)
                    sources.append({"title": getattr(r, "title", url), "url": url})

    findings = "\n".join(b.text for b in response.content if b.type == "text")
    return {"question": question, "findings": findings, "sources": sources}


def _research_open(question: str, topic: str) -> dict:
    results = duckduckgo_search(f"{topic} {question}", max_results=6)
    results += duckduckgo_search(question, max_results=4)

    sources: list[dict] = []
    seen: set[str] = set()
    for r in results:
        if r["url"] and r["url"] not in seen:
            seen.add(r["url"])
            sources.append(r)

    search_block = "\n\n".join(
        f"[{i+1}] {s['title']}\nURL: {s['url']}\n{s['snippet']}" for i, s in enumerate(sources)
    ) or "No search results available."

    user = (
        f"Overall research topic: {topic}\n\nYour sub-question: {question}\n\n"
        f"WEB SEARCH RESULTS:\n{search_block}\n\n"
        "Answer the sub-question using only these results. Cite by URL."
    )
    findings = chat(SYSTEM, user, max_tokens=4000)
    return {
        "question": question,
        "findings": findings,
        "sources": [{"title": s["title"], "url": s["url"]} for s in sources],
    }
