"""SQLite store for runs, sources, and citations.

Spec calls for PostgreSQL in production; SQLite keeps local dev zero-config.
Swap the connection layer for psycopg when deploying.
"""
from __future__ import annotations

import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent.parent / "research.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY,
    topic TEXT NOT NULL,
    title TEXT,
    created_at REAL NOT NULL,
    report_md TEXT
);
CREATE TABLE IF NOT EXISTS citations (
    id INTEGER PRIMARY KEY,
    run_id INTEGER NOT NULL REFERENCES runs(id),
    n INTEGER NOT NULL,
    title TEXT,
    url TEXT NOT NULL,
    sub_question TEXT
);
"""


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    return conn


def create_run(topic: str) -> int:
    with _conn() as conn:
        cur = conn.execute(
            "INSERT INTO runs (topic, created_at) VALUES (?, ?)", (topic, time.time())
        )
        return cur.lastrowid


def save_citations(run_id: int, citations: list[dict]) -> None:
    with _conn() as conn:
        conn.executemany(
            "INSERT INTO citations (run_id, n, title, url, sub_question) VALUES (?, ?, ?, ?, ?)",
            [(run_id, c["n"], c.get("title"), c["url"], c.get("sub_question")) for c in citations],
        )


def save_report(run_id: int, title: str, report_md: str) -> None:
    with _conn() as conn:
        conn.execute(
            "UPDATE runs SET title = ?, report_md = ? WHERE id = ?", (title, report_md, run_id)
        )


def get_run(run_id: int) -> dict | None:
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        row = conn.execute("SELECT * FROM runs WHERE id = ?", (run_id,)).fetchone()
        if not row:
            return None
        cites = conn.execute(
            "SELECT n, title, url, sub_question FROM citations WHERE run_id = ? ORDER BY n",
            (run_id,),
        ).fetchall()
        return {**dict(row), "citations": [dict(c) for c in cites]}


def list_runs() -> list[dict]:
    with _conn() as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            "SELECT id, topic, title, created_at FROM runs ORDER BY created_at DESC"
        ).fetchall()
        return [dict(r) for r in rows]
