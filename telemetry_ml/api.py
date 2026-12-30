from functools import lru_cache
import joblib
import pandas as pd
from fastapi import FastAPI, Depends
from pydantic import BaseModel, ConfigDict, Field
from .train import OUT, infer

app = FastAPI()


class Sample(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    fps: float = Field(ge=0)
    frame_ms: float = Field(gt=0)
    cpu_pct: float = Field(ge=0, le=100)
    gpu_pct: float = Field(ge=0, le=100)
    watts: float = Field(ge=0)
    mhz: float = Field(ge=0)
    temp_c: float


class Window(BaseModel):
    samples: list[Sample] = Field(min_length=5, max_length=300)


@lru_cache
def bundle():
    return joblib.load(OUT / "bundle.joblib")


@app.post("/score")
def score(window: Window, model=Depends(bundle)):
    return infer(model, pd.DataFrame([s.model_dump() for s in window.samples]))
