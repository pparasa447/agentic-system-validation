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

from observability import investigate, compare, telemetry, power_delta, html_report
from live_stream import stream_lines
import asyncio
import os
import time

st.header("Advanced observability")
uploads=st.file_uploader("Multi-source sanitized logs",type=["log","txt"],accept_multiple_files=True,key="advanced")
advanced_mode=st.selectbox("Advanced analysis mode",["rules","lexical","semantic"])
if st.button("Analyze sources"):
    st.session_state.pop("advanced_report",None)
    try:
        if len(uploads)>16 or sum(f.size for f in uploads)>8_000_000:
            raise ValueError("Input too large")
        sources={f"{i}:{f.name}":f.getvalue().decode("utf-8",errors="replace") for i,f in enumerate(uploads)}
        st.session_state["advanced_report"]=investigate(sources,advanced_mode)
    except (ValueError,OSError,RuntimeError,KeyError,TypeError):
        st.error("Advanced analysis unavailable")
if "advanced_report" in st.session_state:
    result=st.session_state["advanced_report"]
    st.dataframe(result["events"])
    st.dataframe(result["correlations"])
    st.dataframe(result["hypotheses"])
    st.download_button("Download HTML report",html_report(result),"diagnostics.html","text/html")
st.subheader("Regression comparison")
base=st.text_area("Baseline log",max_chars=24000)
candidate=st.text_area("Candidate log",max_chars=24000)
if st.button("Compare builds"):
    st.dataframe(compare({"baseline":base},{"candidate":candidate}))
st.subheader("Hardware telemetry")
if st.button("Sample telemetry for one second"):
    first=telemetry()
    time.sleep(1)
    second=telemetry()
    st.json({"snapshot":second,"power":power_delta(first,second)})
st.subheader("Live capture")
if os.environ.get("ENABLE_LIVE_CAPTURE")=="1":
    source=st.selectbox("Live source",["linux","android"])
    if st.button("Stream for 15 seconds"):
        output=st.empty()
        async def show():
            lines=[]
            async for line in stream_lines(source):
                lines.append(line)
                output.code("\n".join(lines[-100:]))
        try:
            asyncio.run(show())
        except (OSError,ValueError):
            st.error("Capture unavailable")
else:
    st.caption("Live capture disabled. Set ENABLE_LIVE_CAPTURE=1 only on a trusted local host.")

from trace_metrics import summarize, compare_metrics
st.header("Perfetto and turbostat analysis")
trace_kind=st.selectbox("Trace export format",["turbostat","perfetto"])
trace_file=st.file_uploader("Candidate trace export",type=["txt","log","csv"],key="trace_candidate")
trace_base=st.file_uploader("Optional baseline trace export",type=["txt","log","csv"],key="trace_baseline")
if st.button("Analyze trace metrics"):
    st.session_state.pop("trace_result",None)
    try:
        if not trace_file or any(f.size>8000000 for f in [trace_file,trace_base] if f):
            raise ValueError("Missing or oversized export")
        result=summarize(trace_file.getvalue().decode("utf-8"),trace_kind)
        if trace_base:
            result["comparison"]=compare_metrics(summarize(trace_base.getvalue().decode("utf-8"),trace_kind),result)
        st.session_state["trace_result"]=result
    except (ValueError,UnicodeError):
        st.error("Invalid or unsupported trace export")
if "trace_result" in st.session_state:
    result=st.session_state["trace_result"]
    st.dataframe([{"metric":k,**v} for k,v in result["metrics"].items()])
    if "comparison" in result:
        st.dataframe(result["comparison"])
    st.download_button("Download trace HTML report",html_report(result),"trace_metrics.html","text/html")

from graphics import report as graphics_report
st.header("Android graphics frame analysis")
gfx=st.file_uploader("gfxinfo framestats",type=["txt","log"],key="gfx")
sf=st.file_uploader("SurfaceFlinger layer latency",type=["txt","log"],key="sf")
if st.button("Analyze graphics frames"):
    st.session_state.pop("graphics_report",None)
    try:
        if not gfx or not sf or max(gfx.size,sf.size)>8000000:
            raise ValueError("Missing or oversized input")
        st.session_state["graphics_report"]=graphics_report(gfx.getvalue().decode(),sf.getvalue().decode())
    except ValueError:
        st.error("Invalid graphics export")
if "graphics_report" in st.session_state:
    gr=st.session_state["graphics_report"]
    st.metric("App deadline misses",gr["app_deadline_misses"])
    st.metric("Observed layer FPS",gr["surface"]["observed_fps"])
    st.dataframe(gr["app_frames"])
    st.dataframe(gr["surface"]["frames"])
    st.download_button("Download graphics report",html_report(gr),"graphics.html","text/html")

from frame_lifecycle import reconstruct
import altair as alt
st.header("Frame lifecycle waterfall")
life=st.file_uploader("Normalized lifecycle JSON",type=["json"],key="lifecycle")
if life and st.button("Reconstruct frames"):
    st.session_state.pop("lifecycle_result",None)
    try:
        if life.size>8000000: raise ValueError("Too large")
        st.session_state["lifecycle_result"]=reconstruct(**json.loads(life.getvalue()))
    except (ValueError,TypeError,KeyError,AttributeError):
        st.error("Invalid lifecycle export")
if "lifecycle_result" in st.session_state:
    lr=st.session_state["lifecycle_result"]
    st.json(lr["displays"])
    if lr["frames"]:
        idx=st.selectbox("Frame index",range(len(lr["frames"])))
        frame=lr["frames"][idx]
        rows=[{**s,"end_ms":s["start_ms"]+s["duration_ms"]} for s in frame["stages"]]
        if rows:
            st.altair_chart(alt.Chart(alt.Data(values=rows)).mark_bar().encode(x="start_ms:Q",x2="end_ms:Q",y="stage:N",tooltip=["stage","start_ms","duration_ms"]).interactive(),use_container_width=True)
        st.json(frame)
    st.download_button("Download lifecycle report",html_report(lr),"lifecycle.html","text/html")

from system_validation.orchestrator import run as supervisor_run
st.header("Unified supervisor investigation")
bundle=st.file_uploader("Investigation JSON bundle",type=["json"],key="supervisor_bundle")
use_ai=st.checkbox("Enable local AI investigation",key="supervisor_ai")
if bundle and st.button("Run supervisor"):
    st.session_state.pop("supervisor_report",None)
    try:
        from ai_validation import ollama
        if bundle.size>16000000: raise ValueError("Too large")
        st.session_state["supervisor_report"]=supervisor_run(json.loads(bundle.getvalue()),(lambda log,ctx:ollama(log,ctx,"qwen2.5:3b")) if use_ai else None)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,RuntimeError):
        st.error("Investigation unavailable")
if "supervisor_report" in st.session_state:
    st.json(st.session_state["supervisor_report"])
    st.download_button("Download unified report",html_report(st.session_state["supervisor_report"]),"investigation.html","text/html")
