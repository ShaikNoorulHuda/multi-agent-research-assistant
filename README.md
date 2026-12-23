# Multi-Agent Research System

Collaborative research assistant. Six specialized Claude agents divide the work of
producing a cited, presentation-ready research report:

| Agent | Responsibility |
|---|---|
| Coordinator | Decomposes topic into sub-questions; compiles final report |
| Research | Gathers sources per sub-question (server-side web search) |
| Analysis | Extracts facts, cross-checks sources, flags contradictions |
| Synthesis | Organizes findings into a thematic outline |
| Writing | Drafts the full report with inline citations |
| Editor | Reviews for accuracy, tone, citation completeness; revises |

## Architecture

- **LLM**: provider-agnostic (`agents/base.py`). Auto-detects, in order:
  Groq free tier (Llama 3.3 70B) → OpenRouter free models → Anthropic Claude →
  local Ollama. Override with `LLM_PROVIDER` / `RESEARCH_MODEL` in `config.env`.
- **Search**: Anthropic provider uses the server-side `web_search` tool;
  open-source providers use free keyless DuckDuckGo search (`ddgs`).
- **Structured handoffs**: Coordinator decomposition uses structured outputs
  (`output_config.format` JSON schema); other stages hand off markdown.
- **Storage**: SQLite (`research.db`) for runs + citation registry. Swap for
  PostgreSQL in production (`storage/citations_db.py` isolates the SQL).
- **Exports**: Markdown always; Word via `python-docx`; slide deck via `python-pptx`.
- **UI**: Streamlit dashboard with live per-stage progress and one-click export.

```
multi-agent-research/
├── agents/            # one module per agent + shared client (base.py)
├── orchestrator/      # research_pipeline.py — the workflow
├── retrieval/         # web search tool config, PDF/text parsing
├── export/            # docx_export.py, pptx_export.py
├── storage/           # citations_db.py (SQLite)
├── dashboard/         # research_ui.py (Streamlit)
└── tests/             # offline unit tests (no API calls)
```

## Setup

**One-click:** double-click `Start_Research.bat` — it creates the venv, installs
dependencies, asks for a free API key on first run, and opens the dashboard.
See `USER_GUIDE.md` for the full walkthrough.

Manual:

```sh
cd E:\multi-agent-research
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy config.env.example config.env   # paste a free Groq/OpenRouter key
```

## Run

CLI:

```sh
python -m orchestrator.research_pipeline "Competitive landscape of vector databases in 2026"
# report lands in reports/run_<id>.md (+ .docx/.pptx)
```

Dashboard:

```sh
streamlit run dashboard/research_ui.py
```

Tests (offline, no API key needed):

```sh
pytest tests/
```

## Notes

- A full run makes ~10-15 LLM calls plus web searches. On Groq/OpenRouter free
  tiers it costs nothing; on Anthropic expect a few dollars of Opus usage
  (set `RESEARCH_MODEL=claude-sonnet-5` for cheaper Claude runs).
- Research on the sub-questions runs in parallel (3 workers).
- `pause_turn` from long web-search loops is resumed automatically (`agents/base.py`).

## Future improvements

- Private/internal knowledge bases (drop documents through `retrieval/document_parser.py`).
- Independent fact-verification agent with secondary sources.
- Human-in-the-loop edit step before export.
- Scheduled recurring briefs (cron + CLI entry point).
