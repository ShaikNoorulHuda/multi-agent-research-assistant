# Multi-Agent Research System — User Guide

## What is this?

A desktop research assistant that works like a small research team. You type a topic;
six AI agents split the work — planning, web research, fact-checking, outlining,
writing, and editing — and hand you back a polished, fully-cited research report you
can export to Word or PowerPoint with one click.

It runs on **free, open-source LLMs** by default (Llama 3.3 via Groq or OpenRouter,
or a fully local model via Ollama), so there is no mandatory cost.

---

## How to use it (3 steps)

### 1. One-time setup

1. Install Python 3.11+ from https://python.org (tick "Add to PATH" during install).
2. Get a **free** API key (pick one):
   - **Groq** (recommended — fastest): https://console.groq.com/keys → sign up → *Create API Key*
   - **OpenRouter**: https://openrouter.ai/settings/keys
   - **Ollama** (no key, no internet LLM): install from https://ollama.com then run `ollama pull llama3.1`

### 2. Launch

Double-click **`Start_Research.bat`**.

- First run: it opens `config.env` in Notepad — paste your key after `GROQ_API_KEY=`,
  save, close. It then installs everything automatically (one minute).
- Every run after: it just opens the dashboard in your browser.

### 3. Research

1. Type your topic in the box, e.g. *"Competitive landscape of electric vehicle
   batteries in 2026"*.
2. Click **Start research**. Watch the live panel as each agent completes its stage
   (Coordinator → Research → Analysis → Synthesis → Writing → Editor).
3. Read the report with its citation panel on the right.
4. Click **Download Markdown**, **Export Word**, or **Export PowerPoint**.

Past reports stay in the sidebar — click any to reopen it. Everything is stored
locally in `research.db`; nothing leaves your machine except the LLM/search calls.

---

## Why it works this way

Producing a good research report manually takes an analyst hours or days:
finding sources, reading them, cross-checking claims, structuring, writing, editing.
A single AI prompt ("write me a report on X") skips most of those steps and
produces shallow, unverified text.

This system instead **mimics the real workflow** with a dedicated agent per step:

| Stage | Agent | What it prevents |
|---|---|---|
| 1. Plan | Coordinator | Vague, unfocused research — topic is split into 3–6 precise sub-questions |
| 2. Gather | Research | Missing sources — each sub-question gets its own web search pass |
| 3. Verify | Analysis | Hallucinations — facts are cross-checked across sources; contradictions flagged |
| 4. Structure | Synthesis | Rambling output — findings grouped by theme with a narrative arc |
| 5. Write | Writer | Uncited claims — every claim carries an inline [n] citation |
| 6. Review | Editor | Errors and bloat — accuracy, tone, and citation completeness checked, then revised |

Each agent sees only what it needs, does one job well, and hands structured output
to the next — the same reason human teams outperform one overworked generalist.

---

## Where to use it

- **Market research** — competitive landscape reports on demand
- **Investment analysis** — company or sector briefings from public information
- **Academic work** — literature-review starting points with source lists
- **Consulting** — client-ready research decks under deadline
- **Journalism** — structured background research for stories
- **Personal** — any "I need to actually understand X" question

Not for: real-time data (stock prices), paywalled sources, or legal/medical advice.

---

## Benefits

- **Free to run** — open-source Llama models on Groq/OpenRouter free tiers, or
  100% local with Ollama; DuckDuckGo search needs no key either.
- **Fast** — minutes instead of days; sub-questions are researched in parallel.
- **Traceable** — every claim links to a numbered source; citation registry stored
  in a local database.
- **Honest** — contradictions between sources are flagged, not hidden.
- **Consistent** — same report structure and citation style every time, regardless
  of who runs it.
- **Private** — reports and history stay on your machine.
- **Portable output** — Markdown, Word (.docx), PowerPoint (.pptx) in one click.
- **Upgradeable** — drop in an Anthropic key and the same pipeline runs on Claude
  with server-side web search for maximum quality; no code changes.

---

## Choosing a provider

| Provider | Cost | Quality | Speed | Internet | Setup |
|---|---|---|---|---|---|
| **Groq** (Llama 3.3 70B) | Free tier | Good | Very fast | Yes | 2-min signup |
| **OpenRouter** (free models) | Free | Good | Medium | Yes | 2-min signup |
| **Ollama** (local Llama) | Free forever | Depends on your PC | Slow on CPU | LLM offline* | Install + model download |
| **Anthropic Claude** | Paid | Best | Fast | Yes | Paid key |

\* Web search still needs internet; the LLM itself runs offline.

Switch providers anytime: edit `config.env` (set the key and optionally
`LLM_PROVIDER=`), restart via `Start_Research.bat`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| "No API key found" keeps appearing | Open `config.env`, ensure the key is on the line `GROQ_API_KEY=gsk_...` with no spaces |
| Browser doesn't open | Go to http://localhost:8501 manually |
| Rate-limit errors on Groq free tier | Wait a minute and retry, or switch to OpenRouter |
| Slow with Ollama | Use a smaller model: `OLLAMA_MODEL=llama3.2` in config.env |
| Report has few sources | DuckDuckGo throttled — rerun, or narrow the topic |
| `python` not recognized | Reinstall Python with "Add to PATH" checked |
