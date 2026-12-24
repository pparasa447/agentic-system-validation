"""Shared observability services for local, trusted deployments."""
from collections import Counter
from html import escape
from pathlib import Path
import json
import time
from advanced import analyze_sources
from ai_validation import ollama
from knowledge import retrieve
from semantic import semantic_retrieve

def investigate(sources, mode="rules", infer=ollama, retriever=None):
    if mode not in ("rules","lexical","semantic"):
        raise ValueError("Invalid mode")
    if mode == "rules":
        return analyze_sources(sources)
    from langgraph.graph import StateGraph, START, END
    from typing import TypedDict
    class State(TypedDict):
        log: str
        context: dict
        proposals: list
    lookup = retriever or (retrieve if mode=="lexical" else semantic_retrieve)
    def retrieval(s):
        return {"context":{**s["context"],"retrieved_guidance":lookup(s["log"])}}
    def analyst(s):
        return {"proposals":infer(s["log"],s["context"],"qwen2.5:3b")}
    graph=StateGraph(State)
    graph.add_node("retrieve",retrieval)
    graph.add_node("analyst",analyst)
    graph.add_edge(START,"retrieve")
    graph.add_edge("retrieve","analyst")
    graph.add_edge("analyst",END)
    compiled=graph.compile()
    return analyze_sources(sources,lambda log,ctx:compiled.invoke({"log":log,"context":ctx,"proposals":[]})["proposals"])

def compare(baseline, candidate):
    def counts(sources):
        return Counter(e["subsystem"] for e in analyze_sources(sources)["events"])
    a,b=counts(baseline),counts(candidate)
    return [{"subsystem":k,"baseline":a[k],"candidate":b[k],"delta":b[k]-a[k]} for k in sorted(a.keys()|b.keys())]

def telemetry(root=Path("/sys")):
    root=Path(root)
    def number(path):
        try:
            return int(path.read_text().strip())
        except (OSError,ValueError):
            return None
    rapl=[]
    for path in sorted((root/"class/powercap").glob("intel-rapl:*"))[:64]:
        value=number(path/"energy_uj")
        if value is not None:
            rapl.append({"domain":path.name,"energy_uj":value,"max_energy_range_uj":number(path/"max_energy_range_uj")})
    gpu=[]
    for path in sorted((root/"class/drm").glob("card[0-9]*"))[:64]:
        if not path.name[4:].isdigit():
            continue
        busy=number(path/"device/gpu_busy_percent")
        freq=number(path/"gt_cur_freq_mhz")
        if busy is not None or freq is not None:
            gpu.append({"device":path.name,"busy_percent":busy,"frequency_mhz":freq})
    return {"timestamp":time.time(),"rapl":rapl,"gpu":gpu,"status":"available" if rapl or gpu else "unavailable"}

def power_delta(first, second):
    elapsed=second["timestamp"]-first["timestamp"]
    if elapsed<=0:
        return []
    old={x["domain"]:x for x in first["rapl"]}
    result=[]
    for x in second["rapl"]:
        prev=old.get(x["domain"])
        if not prev:
            continue
        delta=x["energy_uj"]-prev["energy_uj"]
        if delta<0:
            maximum=x["max_energy_range_uj"]
            if not maximum or maximum!=prev["max_energy_range_uj"]:
                continue
            delta+=maximum
        if delta>=0:
            result.append({"domain":x["domain"],"average_watts":delta/1e6/elapsed})
    return result

def html_report(report):
    # Escape all untrusted log and model content; no script or remote resources.
    return '<!doctype html><html lang="en"><meta charset="utf-8"><title>System validation report</title><style>body{font:16px system-ui;max-width:1000px;margin:2rem auto;padding:1rem}pre{white-space:pre-wrap;overflow-wrap:anywhere;background:#eee;padding:1rem}</style><h1>System validation report</h1><p>Hypotheses are unverified. Temporal associations do not prove causality.</p><pre>'+escape(json.dumps(report,indent=2,ensure_ascii=False))+'</pre></html>'
