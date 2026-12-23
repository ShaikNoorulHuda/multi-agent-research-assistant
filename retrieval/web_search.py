"""Web search backends.

- Anthropic provider: server-side `web_search_20260209` tool (no key needed).
- Open-source providers (Groq/OpenRouter/Ollama): DuckDuckGo search via the
  `ddgs` package — free, no API key.
"""
from __future__ import annotations


def web_search_tool(max_uses: int = 8, allowed_domains: list[str] | None = None) -> dict:
    """Anthropic server-side tool definition."""
    tool: dict = {"type": "web_search_20260209", "name": "web_search", "max_uses": max_uses}
    if allowed_domains:
        tool["allowed_domains"] = allowed_domains
    return tool


def duckduckgo_search(query: str, max_results: int = 6) -> list[dict]:
    """Free keyless search. Returns [{"title", "url", "snippet"}]."""
    try:
        from ddgs import DDGS  # current package name
    except ImportError:
        from duckduckgo_search import DDGS  # legacy package name

    results: list[dict] = []
    try:
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                results.append(
                    {
                        "title": r.get("title", ""),
                        "url": r.get("href") or r.get("url", ""),
                        "snippet": r.get("body", ""),
                    }
                )
    except Exception as exc:  # rate limits / no results / network: degrade, don't kill the run
        print(f"[search] DuckDuckGo failed for {query!r}: {exc}", flush=True)
    return results
