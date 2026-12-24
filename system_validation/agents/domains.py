"""Deterministic specialists reuse legacy analyzers."""
from advanced import analyze_sources
from trace_metrics import summarize
from native_trace import per_cpu
from observability import power_delta
from frame_lifecycle import reconstruct
from graphics import report as graphics_report
from system_validation.evidence import record

def log_evidence(state, domain, labels):
    events=[e for e in state["log_report"]["events"] if e["subsystem"] in labels]
    return [record(domain,"logs",{"count":len(events),"examples":events[:10]})] if events else []

def connectivity(state):
    return {"connectivity_evidence":log_evidence(state,"connectivity",{"pcie","usb","wifi","bluetooth","memory"})}

def power(state):
    data=state["inputs"]
    result=log_evidence(state,"power",{"power","thermal"})
    if data.get("turbostat"):
        text=data["turbostat"]
        try:
            result.append(record("power","turbostat",summarize(text,"turbostat")))
        except ValueError:
            result.append(record("power","turbostat",{"status":"aggregate_unavailable"}))
        cpus=per_cpu(text)
        if cpus: result.append(record("power","turbostat_per_cpu",cpus))
    if data.get("rapl"):
        result.append(record("power","rapl",power_delta(*data["rapl"])))
    return {"power_evidence":result}

def graphics(state):
    data=state["inputs"]
    result=log_evidence(state,"graphics",{"gpu"})
    if data.get("lifecycle"):
        report=reconstruct(**data["lifecycle"])
        result.append(record("graphics","frame_lifecycle",report["displays"]))
    if data.get("gfxinfo") and data.get("surface_latency"):
        report=graphics_report(data["gfxinfo"],data["surface_latency"])
        result.append(record("graphics","gfxinfo_surface",{"app_deadline_misses":report["app_deadline_misses"],"observed_fps":report["surface"]["observed_fps"]}))
    return {"graphics_evidence":result}

def performance(state):
    result=log_evidence(state,"performance",{"performance","gpu","memory"})
    if state["inputs"].get("perfetto_csv"):
        result.append(record("performance","perfetto_csv",summarize(state["inputs"]["perfetto_csv"],"perfetto")))
    return {"performance_evidence":result}
