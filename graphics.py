"""Android gfxinfo framestats and SurfaceFlinger latency analysis (nanoseconds)."""
import csv
import io
import json
import argparse
from pathlib import Path
from statistics import mean

MAX=8_000_000
SENTINEL=9223372036854775807
def stamp(v):
    try:
        n=int(v)
        return n if 0<n<SENTINEL else None
    except (ValueError,TypeError):
        return None

def interval(a,b):
    return (b-a)/1e6 if a is not None and b is not None and b>=a else None

def gfxinfo(text):
    if len(text)>MAX: raise ValueError("Input too large")
    header=None
    frames=[]
    for n,line in enumerate(text.splitlines(),1):
        fields=next(csv.reader([line]))
        if "IntendedVsync" in fields and "Flags" in fields:
            header=fields
            continue
        if line.strip()=="---PROFILEDATA---":
            header=None
        if not header or len(fields)!=len(header): continue
        row=dict(zip(header,fields))
        if row.get("Flags")!="0": continue
        s=lambda k:stamp(row.get(k))
        start=s("IntendedVsync")
        if start is None: continue
        frames.append({"line":n,"intended_vsync_ns":start,"app_vsync_ns":s("Vsync"),
            "vsync_delay_ms":interval(start,s("Vsync")),
            "ui_to_draw_ms":interval(s("HandleInputStart"),s("DrawStart")),
            "draw_to_submit_ms":interval(s("DrawStart"),s("IssueDrawCommandsStart")),
            "submit_to_gpu_complete_ms":interval(s("IssueDrawCommandsStart"),s("GpuCompleted")),
            "app_frame_ms":interval(start,s("FrameCompleted")),
            "deadline_missed":s("FrameCompleted")>s("FrameDeadline") if s("FrameCompleted") and s("FrameDeadline") else None})
    return frames

def surface_latency(text):
    if len(text)>MAX: raise ValueError("Input too large")
    lines=text.splitlines()
    if not lines: raise ValueError("Missing refresh period")
    period=stamp(lines[0].strip())
    if not period: raise ValueError("Invalid refresh period")
    frames=[]
    for n,line in enumerate(lines[1:],2):
        fields=line.split()
        if len(fields)!=3: continue
        desired,present,ready=map(stamp,fields)
        if not present: continue
        frames.append({"line":n,"desired_ns":desired,"present_ns":present,"ready_ns":ready,
            "desired_to_present_ms":interval(desired,present),"ready_to_present_ms":interval(ready,present)})
    frames.sort(key=lambda f:f["present_ns"])
    times=sorted(set(f["present_ns"] for f in frames))
    gaps=[b-a for a,b in zip(times,times[1:])]
    return {"refresh_period_ns":period,"nominal_hz":1e9/period,"observed_fps":1e9/mean(gaps) if gaps else None,
        "long_present_intervals":sum(g>1.5*period for g in gaps),"frames":frames}

def report(app,sf):
    frames=gfxinfo(app)
    surface=surface_latency(sf)
    return {"app_frames":frames,"surface":surface,"app_deadline_misses":sum(f["deadline_missed"] is True for f in frames),
        "limitations":"Independent app and layer samples; no frame-token join. Submit-to-GPU-complete includes queueing, not pure GPU execution. Present timestamps are not photon measurements."}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("gfxinfo",type=Path)
    p.add_argument("surface",type=Path)
    a=p.parse_args()
    if any(f.stat().st_size>MAX for f in (a.gfxinfo,a.surface)): p.error("Input too large")
    print(json.dumps(report(a.gfxinfo.read_text(),a.surface.read_text()),indent=2))
