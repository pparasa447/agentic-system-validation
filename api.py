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
