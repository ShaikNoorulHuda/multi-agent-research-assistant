"""Streamlit UI: submit a topic, watch stage progress, view/export the report.

Run:  streamlit run dashboard/research_ui.py
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import streamlit as st

from orchestrator.research_pipeline import run_pipeline
from storage import citations_db

STAGES = ["coordinator", "research", "analysis", "synthesis", "writing", "editor", "compile", "done"]

st.set_page_config(page_title="Multi-Agent Research", layout="wide")
st.title("Multi-Agent Research System")

from agents.base import MODEL, PROVIDER

with st.sidebar:
    st.caption(f"Provider: **{PROVIDER}** · Model: `{MODEL}`")
    st.header("Past runs")
    for run in citations_db.list_runs():
        label = run["title"] or run["topic"]
        if st.button(f"#{run['id']} {label[:40]}", key=f"run{run['id']}"):
            st.session_state["view_run"] = run["id"]

topic = st.text_input("Research topic", placeholder="e.g. The competitive landscape of vector databases in 2026")

if st.button("Start research", type="primary", disabled=not topic):
    status_area = st.status("Running pipeline…", expanded=True)
    prog = st.progress(0.0)

    def progress(stage: str, detail: str) -> None:
        status_area.write(f"**{stage}** — {detail}")
        prog.progress((STAGES.index(stage) + 1) / len(STAGES))

    try:
        result = run_pipeline(topic, progress)
    except Exception as exc:
        status_area.update(label="Failed", state="error")
        st.error(
            f"The research pipeline stopped: {exc}\n\n"
            f"Check the LLM provider ({PROVIDER}, model `{MODEL}`) is reachable."
        )
        st.stop()
    status_area.update(label="Complete", state="complete")
    st.session_state["view_run"] = result["run_id"]

run_id = st.session_state.get("view_run")
if run_id:
    run = citations_db.get_run(run_id)
    if run and not run["report_md"]:
        st.warning(f"Run #{run_id} did not finish, so it has no report.")
    if run and run["report_md"]:
        col_report, col_cites = st.columns([3, 1])
        with col_report:
            st.markdown(run["report_md"])
        with col_cites:
            st.subheader("Citations")
            for c in run["citations"]:
                st.markdown(f"**[{c['n']}]** [{c['title']}]({c['url']})")

        result_dict = {
            "title": run["title"] or run["topic"],
            "topic": run["topic"],
            "report_md": run["report_md"],
            "citations": run["citations"],
        }
        from export.docx_export import export_docx
        from export.pptx_export import export_pptx

        reports_dir = ROOT / "reports"
        docx_path = export_docx(result_dict, reports_dir / f"run_{run_id}.docx")
        pptx_path = export_pptx(result_dict, reports_dir / f"run_{run_id}.pptx")

        d1, d2, d3 = st.columns(3)
        with d1:
            st.download_button("Download Markdown", run["report_md"], f"report_{run_id}.md")
        with d2:
            st.download_button(
                "Download Word (.docx)", docx_path.read_bytes(), f"report_{run_id}.docx"
            )
        with d3:
            st.download_button(
                "Download PowerPoint (.pptx)", pptx_path.read_bytes(), f"report_{run_id}.pptx"
            )
