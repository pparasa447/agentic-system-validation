"""Collect evidence without claiming cross-capture causation."""
from system_validation.evidence import record
def correlation(state):
    records=[]
    for name in state["plan"]:
        records.extend(state.get(name+"_evidence",[]))
    links=state["log_report"]["correlations"]
    if links: records.append(record("correlation","logs",{"count":len(links),"examples":links[:20]}))
    return {"records":records}
