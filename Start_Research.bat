@echo off
REM ============================================================
REM  Multi-Agent Research System - one-click launcher
REM  First run: creates a virtual env and installs dependencies.
REM  Then: opens the dashboard in your browser automatically.
REM ============================================================
cd /d "%~dp0"
title Multi-Agent Research System

if not exist "config.env" (
    if not defined GROQ_API_KEY if not defined OPENROUTER_API_KEY if not defined ANTHROPIC_API_KEY (
        echo.
        echo  No API key found.
        echo  1. Copy  config.env.example  to  config.env
        echo  2. Paste a free key from https://console.groq.com/keys
        echo     ^(or run Ollama locally - then no key is needed^)
        echo.
        copy /y config.env.example config.env >nul
        notepad config.env
    )
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment ^(first run only^)...
    python -m venv .venv
)

call ".venv\Scripts\activate.bat"

python -c "import streamlit, openai, ddgs" 2>nul
if errorlevel 1 (
    echo Installing dependencies ^(first run only, takes a minute^)...
    python -m pip install -q -r requirements.txt
)

echo.
echo Starting dashboard - your browser will open shortly...
python -m streamlit run dashboard\research_ui.py
pause
