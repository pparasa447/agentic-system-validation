"""Token-based frame reconstruction; normalized explicit stage evidence only."""
import json
import math
from collections import defaultdict, Counter
from pathlib import Path
from native_trace import native, investigate_metrics
from trace_metrics import summarize
from observability import power_delta

STAGES=("vsync_app","ui","renderthread","gpu","acquire_fence","vsync_sf","composition","present_fence")
def percentiles(values):
    values=sorted(values)
    return {f"p{p}":values[max(0,math.ceil(p*len(values)/100)-1)] if values else None for p in (50,90,95,99)}

def reconstruct(actual, expected=(), stages=()):
    if sum(map(len,(actual,expected,stages)))>12000:
        raise ValueError("Too many rows")
    def key(r):
        return (r.get("display_id","unknown"),r.get("display_frame_token"))
    def valid(r):
        return type(r.get("ts")) is int and type(r.get("dur")) is int and r["dur"]>=0
    displays=defaultdict(list)
    targets=defaultdict(list)
    evidence=defaultdict(list)
    for r in actual:
        if valid(r) and r.get("surface_frame_token") in (None,0,-1) and r.get("display_frame_token") not in (None,0,-1):
            displays[key(r)].append(r)
    for r in expected:
        if valid(r):
            targets[(key(r),r.get("surface_frame_token"),r.get("layer_name"))].append(r)
    for s in stages:
        if valid(s) and s.get("stage") in STAGES and s.get("display_frame_token") not in (None,0,-1):
            evidence[(key(s),s.get("surface_frame_token"))].append(s)
    frames=[]
    for r in actual:
        token=r.get("surface_frame_token")
        if not valid(r) or token in (None,0,-1): continue
        k=key(r)
        matches=displays[k] if k[1] not in (None,0,-1) else []
        display=matches[0] if len(matches)==1 else None
        exp=targets[(k,token,r.get("layer_name"))]
        end=display["ts"]+display["dur"] if display else None
        latency=(end-r["ts"])/1e6 if end is not None and end>=r["ts"] else None
        selected=evidence[(k,token)] if k[1] not in (None,0,-1) else []
        shared=evidence[(k,None)] if display else []
        timeline=[{"stage":s["stage"],"start_ms":(s["ts"]-r["ts"])/1e6,"duration_ms":s["dur"]/1e6} for s in selected+shared]
        frames.append({"display_id":k[0],"display_frame_token":k[1],"surface_frame_token":token,"layer":r.get("layer_name"),"app_duration_ms":r["dur"]/1e6,"app_to_display_end_ms":latency,"expected_app_duration_ms":exp[0]["dur"]/1e6 if len(exp)==1 else None,"jank_type":r.get("jank_type") or "unknown","join_status":"matched" if display else "ambiguous_or_missing","stages":timeline,"missing_stages":[s for s in STAGES if not any(t["stage"]==s for t in timeline)]})
    groups=defaultdict(list)
    for frame in frames: groups[str(frame["display_id"])].append(frame)
    return {"frames":frames,"displays":{k:{"frames":len(v),"app_ms":percentiles([f["app_duration_ms"] for f in v]),"app_to_display_end_ms":percentiles([f["app_to_display_end_ms"] for f in v if f["app_to_display_end_ms"] is not None]),"jank_labels":dict(Counter(f["jank_type"] for f in v))} for k,v in groups.items()},"limitations":"Display timeline end is a presentation proxy, not physical scanout. Stage rows require explicit token attribution. Unknown display IDs are not physical display identities."}

def from_native(path):
    result=native(path)
    return reconstruct(result["frame_tokens"]["rows"],result["expected_frame_tokens"]["rows"])

def power_rca(report,turbostat=None,rapl=None,infer=None):
    metrics={"display_summary":report["displays"]}
    if turbostat: metrics["turbostat"]=summarize(turbostat,"turbostat")["metrics"]
    if rapl: metrics["rapl_average_watts"]=power_delta(*rapl)
    metrics["scope"]="Capture-level association only; no synchronized per-frame power attribution."
    return investigate_metrics(metrics,infer)

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("file",type=Path)
    p.add_argument("--native",action="store_true")
    p.add_argument("--turbostat",type=Path)
    p.add_argument("--rapl",type=Path)
    p.add_argument("--ai",action="store_true")
    a=p.parse_args()
    if not a.native and a.file.stat().st_size>8_000_000: p.error("Input too large")
    result=from_native(a.file) if a.native else reconstruct(**json.loads(a.file.read_text()))
    if a.ai: result["rca"]=power_rca(result,a.turbostat.read_text() if a.turbostat else None,json.loads(a.rapl.read_text()) if a.rapl else None)
    print(json.dumps(result,indent=2))
