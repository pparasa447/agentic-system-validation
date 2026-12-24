"""Specialized bounded planning, analysis and reporting workflow."""
import argparse
import json
from pathlib import Path
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from ai_validation import MAX_CHARS, ollama, verify
from knowledge import retrieve
from validation import analyze

class State(TypedDict, total=False):
    log: str
    baseline: dict
    context: list
    plan: list
    proposals: list
    report: dict

def run_agents(log, infer, retriever=retrieve):
    if len(log) > MAX_CHARS:
        raise ValueError("Log too large")
    def planner(s):
        baseline = analyze(s["log"])
        return {"baseline": baseline, "plan": sorted({f["subsystem"] for f in baseline["findings"]})}
    def retrieval(s):
        return {"context": retriever(s["log"])}
    def analyst(s):
        return {"proposals": infer(s["log"], {**s["baseline"], "retrieved_guidance": s["context"]})}
    def reporter(s):
        return {"report": {"plan": s["plan"], "baseline": s["baseline"], "retrieved_guidance": s["context"], "ai_hypotheses": verify(s["log"], s["proposals"])}}
    graph = StateGraph(State)
    for name, fn in [("planner", planner), ("retrieval", retrieval), ("analyst", analyst), ("reporter", reporter)]:
        graph.add_node(name, fn)
    for a,b in [(START,"planner"),("planner","retrieval"),("retrieval","analyst"),("analyst","reporter"),("reporter",END)]:
        graph.add_edge(a,b)
    return graph.compile().invoke({"log":log})["report"]

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("log", type=Path)
    parser.add_argument("--model", default="qwen2.5:3b")
    args = parser.parse_args()
    print(json.dumps(run_agents(args.log.read_text(), lambda log, ctx: ollama(log, ctx, args.model)), indent=2))
