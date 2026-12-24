"""Local native Perfetto analysis with fixed SQL and explicit clock alignment."""
import argparse
import json
import math
from pathlib import Path
from collections import defaultdict
from statistics import mean
from trace_metrics import TURBO, numeric
from advanced import correlate

QUERIES={
 "expected_frame_tokens": "SELECT ts,dur,display_frame_token,surface_frame_token,layer_name FROM expected_frame_timeline_slice WHERE dur>0 ORDER BY ts LIMIT 1000",
 "frame_tokens": "SELECT ts,dur,display_frame_token,surface_frame_token,layer_name,jank_type FROM actual_frame_timeline_slice WHERE dur>0 ORDER BY ts LIMIT 1000",
 "graphics_slices": "SELECT ts,dur,name,track_id FROM slice WHERE dur>0 AND (name LIKE '%Choreographer#doFrame%' OR name LIKE '%DrawFrame%' OR name LIKE '%VSYNC%' OR name LIKE '%SurfaceFlinger%') ORDER BY ts LIMIT 1000",
 "scheduling": "SELECT cpu, utid, SUM(dur)/1e6 AS runtime_ms, COUNT(*) AS slices FROM sched WHERE dur>0 GROUP BY cpu,utid ORDER BY runtime_ms DESC LIMIT 100",
 "wakeup_to_run": "SELECT utid, COUNT(*) AS samples, AVG(dur)/1e6 AS mean_ms, MAX(dur)/1e6 AS max_ms FROM thread_state WHERE state='R' AND dur>0 GROUP BY utid ORDER BY max_ms DESC LIMIT 100",
 "frames": "SELECT ts, dur/1e6 AS duration_ms, jank_type FROM actual_frame_timeline_slice WHERE dur>0 ORDER BY dur DESC LIMIT 100",
 "gpu_render": "SELECT ts, dur/1e6 AS duration_ms, name FROM gpu_slice WHERE dur>0 ORDER BY dur DESC LIMIT 100",
 "dvfs": "SELECT t.cpu, COUNT(*) AS samples, AVG(c.value)/1000.0 AS mean_mhz, MIN(c.value)/1000.0 AS min_mhz, MAX(c.value)/1000.0 AS max_mhz FROM counter c JOIN cpu_counter_track t ON c.track_id=t.id WHERE t.name='cpufreq' GROUP BY t.cpu LIMIT 256",
 "idle": "SELECT t.cpu,c.value AS state,COUNT(*) AS transitions FROM counter c JOIN cpu_counter_track t ON c.track_id=t.id WHERE t.name='cpuidle' GROUP BY t.cpu,c.value LIMIT 256",
 "timeline": "SELECT c.ts,t.cpu,t.name,c.value FROM counter c JOIN cpu_counter_track t ON c.track_id=t.id WHERE t.name IN ('cpufreq','cpuidle') ORDER BY c.ts LIMIT 1000"
}
def query_trace(tp):
    results={}
    for name,sql in QUERIES.items():
        try:
            rows=[{k:v for k,v in vars(row).items() if not k.startswith("_")} for row in tp.query(sql)]
            results[name]={"status":"ok" if rows else "no_data","rows":rows}
        except Exception as exc:
            results[name]={"status":"unavailable","error_type":type(exc).__name__,"rows":[]}
    return results

def native(path):
    path=Path(path)
    if not path.is_file() or path.stat().st_size>256_000_000:
        raise ValueError("Expected local trace up to 256 MB")
    from perfetto.trace_processor import TraceProcessor
    with TraceProcessor(trace=str(path.resolve())) as tp:
        return query_trace(tp)

def per_cpu(text):
    if len(text)>8_000_000:
        raise ValueError("Input too large")
    header=None
    groups=defaultdict(lambda:defaultdict(list))
    for n,line in enumerate(text.splitlines(),1):
        fields=line.split()
        if "CPU" in fields and any(k in TURBO for k in fields):
            header=fields
            continue
        if not header or len(fields)!=len(header):
            continue
        row=dict(zip(header,fields))
        cpu=row.get("CPU","")
        if not cpu.isdigit():
            continue
        for k in TURBO:
            v=numeric(row.get(k))
            if v is not None:
                groups[cpu][k].append((n,v))
    return {cpu:{k:{"mean":mean(v for _,v in pts),"samples":len(pts),"unit":TURBO[k],"lines":[n for n,_ in pts[:20]]} for k,pts in metrics.items()} for cpu,metrics in groups.items()}

def align(events, offsets):
    """Offsets map each source clock in seconds to a common epoch; no guessing."""
    normalized=[]
    for i,e in enumerate(events):
        source=e["source"]
        if source not in offsets:
            continue
        ts=float(e["timestamp"])+float(offsets[source])
        if not math.isfinite(ts):
            raise ValueError("Nonfinite timestamp")
        normalized.append({**e,"timestamp":ts,"id":str(i)})
    return {"events":normalized,"correlations":correlate(normalized),"unaligned_count":len(events)-len(normalized)}

def investigate_metrics(metrics, infer=None):
    from typing import TypedDict
    from langgraph.graph import StateGraph,START,END
    from knowledge import retrieve
    from ai_validation import ollama,verify
    lines=[json.dumps({"metric":k,"evidence":v},default=str)[:1800] for k,v in metrics.items()][:12]
    log="\n".join(lines)
    class State(TypedDict):
        context: list
        hypotheses: list
    def retrieval(s):
        return {"context":retrieve(log)}
    def analyst(s):
        proposals=(infer or ollama)(log,{"retrieved_guidance":s["context"]},"qwen2.5:3b")
        return {"hypotheses":verify(log,proposals)}
    g=StateGraph(State)
    g.add_node("retrieve",retrieval)
    g.add_node("analyst",analyst)
    g.add_edge(START,"retrieve")
    g.add_edge("retrieve","analyst")
    g.add_edge("analyst",END)
    return g.compile().invoke({"context":[],"hypotheses":[]})

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["perfetto","turbostat"])
    p.add_argument("file",type=Path)
    p.add_argument("--ai",action="store_true")
    a=p.parse_args()
    if a.kind=="turbostat" and a.file.stat().st_size>8_000_000:
        p.error("Input too large")
    result=native(a.file) if a.kind=="perfetto" else per_cpu(a.file.read_text())
    print(json.dumps({"metrics":result,"rca":investigate_metrics(result) if a.ai else None},indent=2,default=str))
