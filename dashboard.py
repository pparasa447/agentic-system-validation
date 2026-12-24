import json
import sqlite3
from history import record, recent
from pathlib import Path
from collections import Counter
import streamlit as st
from service import report

st.set_page_config(page_title="System Validation", layout="wide")
st.title("Agentic System Validation")
st.caption("Local diagnostic prototype. Hypotheses are not confirmed root causes.")
mode = st.selectbox("Analysis mode", ["rules","lexical","semantic"])
upload = st.file_uploader("Upload synthetic or sanitized log", type=["log","txt"])
examples = Path(__file__).parent / "sample_logs" / "complex"
example = st.selectbox("Built-in synthetic scenario", ["None"] + sorted(p.name for p in examples.glob("*.log")))
manual = st.text_area("Or paste log text", value=(examples / example).read_text() if example != "None" else "", max_chars=24000, key="log_" + example)
save_history = st.checkbox("Save summary counts locally (opt-in)")
if st.button("Analyze"):
    st.session_state.pop("report", None)
    if upload and upload.size > 96000:
        st.error("File too large")
    else:
        try:
            log = upload.getvalue().decode("utf-8", errors="replace") if upload else manual
            with st.spinner("Analyzing"):
                st.session_state["report"] = report(log, mode)
                if save_history:
                    try:
                        record(Path.home() / ".validation_history.db", mode, st.session_state["report"])
                    except (OSError, sqlite3.Error):
                        st.warning("Analysis succeeded, but history could not be saved.")
        except Exception:
            st.error("Analysis failed. Check input and local model availability.")
if "report" in st.session_state:
    result = st.session_state["report"]
    findings = result["baseline"]["findings"]
    st.metric("Rule findings", len(findings))
    if findings:
        st.bar_chart(dict(Counter(f["subsystem"] for f in findings)))
        st.dataframe(findings)
    st.json(result)
    st.download_button("Download JSON report", json.dumps(result, indent=2), "report.json", "application/json")

if st.checkbox("Show local regression history"):
    try:
        st.dataframe(recent(Path.home() / ".validation_history.db"))
    except (OSError, sqlite3.Error):
        st.warning("History is unavailable.")
