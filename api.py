from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from service import report

app = FastAPI(title="Agentic System Validation", version="0.4.0")

class AnalysisRequest(BaseModel):
    log: str = Field(max_length=24000)
    mode: Literal["rules","lexical","semantic"] = "rules"

@app.get("/health")
def health():
    return {"status":"ok"}

@app.post("/analyze")
def analyze_request(request: AnalysisRequest):
    try:
        return report(request.log, request.mode)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError):
        raise HTTPException(503, "Analysis unavailable; check local model service and input.") from None

from fastapi.responses import HTMLResponse, StreamingResponse
from observability import investigate, compare, telemetry, html_report
from live_stream import stream_lines
import os
import json

class AdvancedRequest(BaseModel):
    sources: dict[str,str] = Field(max_length=16)
    mode: Literal["rules","lexical","semantic"] = "rules"

class ComparisonRequest(BaseModel):
    baseline: dict[str,str] = Field(max_length=16)
    candidate: dict[str,str] = Field(max_length=16)

@app.post("/advanced")
def advanced_request(request: AdvancedRequest):
    try:
        return investigate(request.sources,request.mode)
    except (ValueError,OSError,RuntimeError,KeyError,TypeError):
        raise HTTPException(400,"Advanced analysis unavailable") from None

@app.post("/compare")
def comparison_request(request: ComparisonRequest):
    try:
        return compare(request.baseline,request.candidate)
    except ValueError:
        raise HTTPException(400,"Invalid comparison input") from None

@app.post("/report/html",response_class=HTMLResponse)
def report_html(request: AdvancedRequest):
    return HTMLResponse(html_report(advanced_request(request)))

@app.get("/telemetry")
def telemetry_request():
    return telemetry()

@app.get("/stream/{source}")
async def stream_request(source: Literal["linux","android"]):
    if os.environ.get("ENABLE_LIVE_CAPTURE")!="1":
        raise HTTPException(403,"Live capture disabled")
    async def events():
        try:
            async for line in stream_lines(source):
                yield "data: "+json.dumps({"line":line})+"\n\n"
        except (OSError,ValueError):
            yield 'data: {"error":"Capture unavailable"}\n\n'
    return StreamingResponse(events(),media_type="text/event-stream")

from trace_metrics import summarize, compare_metrics
class TraceRequest(BaseModel):
    kind: Literal["turbostat","perfetto"]
    text: str = Field(max_length=8000000)
    baseline: str | None = Field(default=None,max_length=8000000)

@app.post("/trace/metrics")
def trace_request(request: TraceRequest):
    try:
        result=summarize(request.text,request.kind)
        if request.baseline is not None:
            result["comparison"]=compare_metrics(summarize(request.baseline,request.kind),result)
        return result
    except ValueError:
        raise HTTPException(400,"Invalid or unsupported trace export") from None

from graphics import report as graphics_report
class GraphicsRequest(BaseModel):
    gfxinfo: str = Field(max_length=8000000)
    surface_latency: str = Field(max_length=8000000)

@app.post("/graphics")
def graphics_request(request: GraphicsRequest):
    try:
        return graphics_report(request.gfxinfo,request.surface_latency)
    except ValueError:
        raise HTTPException(400,"Invalid graphics export") from None

from frame_lifecycle import reconstruct
class LifecycleRequest(BaseModel):
    actual: list[dict] = Field(max_length=4000)
    expected: list[dict] = Field(default_factory=list,max_length=4000)
    stages: list[dict] = Field(default_factory=list,max_length=4000)
@app.post("/graphics/lifecycle")
def lifecycle_request(request: LifecycleRequest):
    try:
        return reconstruct(**request.model_dump())
    except (ValueError,TypeError,KeyError,AttributeError):
        raise HTTPException(400,"Invalid lifecycle data") from None

from system_validation.orchestrator import run as supervisor_run
@app.post("/investigate")
def investigate_request(inputs: dict):
    try:
        return supervisor_run(inputs)
    except (ValueError,TypeError,KeyError,AttributeError):
        raise HTTPException(400,"Invalid investigation input") from None
