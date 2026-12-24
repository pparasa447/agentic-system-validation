"""Bounded supervisor graph with conditional specialist routing."""
from typing import TypedDict
from langgraph.graph import StateGraph,START,END
from knowledge import retrieve
from system_validation.agents.supervisor import supervisor
from system_validation.agents.domains import connectivity,power,graphics,performance
from system_validation.agents.correlation import correlation
from system_validation.agents.rca import rca
class State(TypedDict,total=False):
    inputs:dict
    plan:list
    log_report:dict
    connectivity_evidence:list
    power_evidence:list
    graphics_evidence:list
    performance_evidence:list
    records:list
    hypotheses:list
    retrieved_guidance:list

def run(inputs,infer=None,retriever=retrieve):
    import json
    if len(json.dumps(inputs))>16_000_000: raise ValueError("Input too large")
    graph=StateGraph(State)
    graph.add_node("supervisor",supervisor)
    nodes={"connectivity":connectivity,"power":power,"graphics":graphics,"performance":performance}
    for name,fn in nodes.items(): graph.add_node(name,fn)
    graph.add_node("correlation",correlation)
    graph.add_node("rca",lambda s:rca(s,infer,retriever))
    graph.add_edge(START,"supervisor")
    def next_node(after=None):
        def route(s):
            plan=s["plan"]
            index=0 if after is None else plan.index(after)+1
            return plan[index] if index<len(plan) else "correlation"
        return route
    graph.add_conditional_edges("supervisor",next_node(),list(nodes)+["correlation"])
    for name in nodes: graph.add_conditional_edges(name,next_node(name),list(nodes)+["correlation"])
    graph.add_edge("correlation","rca")
    graph.add_edge("rca",END)
    result=graph.compile().invoke({"inputs":inputs})
    return {k:result[k] for k in ("plan","records","hypotheses","retrieved_guidance")}
