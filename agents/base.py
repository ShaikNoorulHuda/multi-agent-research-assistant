"""Provider-agnostic LLM layer for all agents.

Supported providers (auto-detected, override with LLM_PROVIDER env var):

  groq        - free tier, open-source Llama models   (GROQ_API_KEY)
  openrouter  - free open-source models               (OPENROUTER_API_KEY)
  ollama      - fully local, no key, no internet LLM  (http://localhost:11434)
  anthropic   - Claude, highest quality               (ANTHROPIC_API_KEY)

Keys can be placed in config.env at the project root (KEY=VALUE lines).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_config_env() -> None:
    cfg = ROOT / "config.env"
    if not cfg.exists():
        return
    for line in cfg.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_config_env()

OPENAI_COMPAT = {
    "groq": {
        "base_url": "https://api.groq.com/openai/v1",
        "key_env": "GROQ_API_KEY",
        "default_model": "llama-3.3-70b-versatile",
    },
    "openrouter": {
        "base_url": "https://openrouter.ai/api/v1",
        "key_env": "OPENROUTER_API_KEY",
        "default_model": "meta-llama/llama-3.3-70b-instruct:free",
    },
    "ollama": {
        "base_url": os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
        "key_env": None,
        "default_model": os.environ.get("OLLAMA_MODEL", ""),  # resolved at runtime
    },
}


def _ollama_installed_model() -> str:
    """Pick the largest model actually pulled into local Ollama."""
    import urllib.request

    base = OPENAI_COMPAT["ollama"]["base_url"].removesuffix("/v1")
    try:
        with urllib.request.urlopen(f"{base}/api/tags", timeout=3) as resp:
            models = json.load(resp).get("models", [])
    except Exception:
        return "llama3.1"
    if not models:
        raise RuntimeError(
            "Ollama is running but has no models. Run:  ollama pull qwen2.5:7b"
        )
    return max(models, key=lambda m: m.get("size", 0))["name"]


def detect_provider() -> str:
    explicit = os.environ.get("LLM_PROVIDER", "").lower().strip()
    if explicit:
        return explicit
    if os.environ.get("GROQ_API_KEY"):
        return "groq"
    if os.environ.get("OPENROUTER_API_KEY"):
        return "openrouter"
    if os.environ.get("ANTHROPIC_API_KEY"):
        return "anthropic"
    return "ollama"


PROVIDER = detect_provider()


def model_name() -> str:
    if os.environ.get("RESEARCH_MODEL"):
        return os.environ["RESEARCH_MODEL"]
    if PROVIDER == "anthropic":
        return "claude-opus-4-8"
    if PROVIDER == "ollama" and not OPENAI_COMPAT["ollama"]["default_model"]:
        return _ollama_installed_model()
    return OPENAI_COMPAT[PROVIDER]["default_model"]


MODEL = model_name()

_anthropic_client = None
_openai_client = None

# server-side tool loops pause after 10 iterations; cap how often we resume them
MAX_CONTINUATIONS = 5


def anthropic_client():
    global _anthropic_client
    if _anthropic_client is None:
        import anthropic

        _anthropic_client = anthropic.Anthropic()
    return _anthropic_client


def openai_client():
    global _openai_client
    if _openai_client is None:
        from openai import OpenAI

        cfg = OPENAI_COMPAT[PROVIDER]
        api_key = os.environ.get(cfg["key_env"], "") if cfg["key_env"] else "ollama"
        _openai_client = OpenAI(base_url=cfg["base_url"], api_key=api_key or "missing")
    return _openai_client


def chat(system: str, user: str, *, max_tokens: int = 8000) -> str:
    """One agent turn -> plain text. Works on every provider."""
    if PROVIDER == "anthropic":
        return _anthropic_chat(system, user, max_tokens=max_tokens)

    resp = openai_client().chat.completions.create(
        model=MODEL,
        max_tokens=max_tokens,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    )
    return resp.choices[0].message.content or ""


def _anthropic_chat(system: str, user: str, *, max_tokens: int, tools: list | None = None):
    messages: list[dict] = [{"role": "user", "content": user}]
    kwargs: dict = dict(
        model=MODEL,
        max_tokens=max_tokens,
        system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
        thinking={"type": "adaptive"},
    )
    if tools:
        kwargs["tools"] = tools
    for _ in range(MAX_CONTINUATIONS + 1):
        with anthropic_client().messages.stream(messages=messages, **kwargs) as stream:
            response = stream.get_final_message()
        if response.stop_reason != "pause_turn":
            break
        messages = [
            {"role": "user", "content": user},
            {"role": "assistant", "content": response.content},
        ]
    if tools:
        return response  # caller needs full content blocks (search results)
    return "\n".join(b.text for b in response.content if b.type == "text")


def anthropic_chat_with_tools(system: str, user: str, tools: list, *, max_tokens: int = 16000):
    """Anthropic-only path used by the research agent (server-side web search)."""
    return _anthropic_chat(system, user, max_tokens=max_tokens, tools=tools)


def chat_json(system: str, user: str, schema: dict, *, max_tokens: int = 8000) -> dict:
    """Agent turn that must return JSON matching `schema`."""
    if PROVIDER == "anthropic":
        response = anthropic_client().messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            thinking={"type": "adaptive"},
            messages=[{"role": "user", "content": user}],
            output_config={"format": {"type": "json_schema", "schema": schema}},
        )
        text = "\n".join(b.text for b in response.content if b.type == "text")
        return json.loads(text)

    prompt = (
        f"{user}\n\nRespond ONLY with a JSON object matching this schema, no prose:\n"
        f"{json.dumps(schema)}"
    )
    text = chat(system, prompt, max_tokens=max_tokens)
    return _extract_json(text)


def _extract_json(text: str) -> dict:
    """Parse JSON from model output that may be wrapped in prose or code fences."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fenced:
        return json.loads(fenced.group(1))
    brace = re.search(r"\{.*\}", text, re.DOTALL)
    if brace:
        return json.loads(brace.group(0))
    raise ValueError(f"Model did not return JSON:\n{text[:500]}")
