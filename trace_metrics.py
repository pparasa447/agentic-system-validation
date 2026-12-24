"""Offline turbostat summary and Perfetto SQL-export analysis."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
from statistics import mean

MAX_INPUT=8_000_000
TURBO={"Busy%":"percent","Bzy_MHz":"MHz","Avg_MHz":"MHz","PkgWatt":"W","CorWatt":"W","GFXWatt":"W","PkgTmp":"C","CoreTmp":"C","CPU%c1":"percent","CPU%c6":"percent","CPU%c7":"percent","Pkg%pc2":"percent","Pkg%pc6":"percent","Pkg%pc8":"percent","Pkg%pc10":"percent","IRQ":"count"}
PERFETTO={"cpu_busy_pct":"percent","cpu_freq_mhz":"MHz","frame_duration_ms":"ms","jank_pct":"percent","idle_residency_pct":"percent"}

def numeric(value):
    try:
        x=float(value)
        return x if math.isfinite(x) else None
    except (ValueError,TypeError):
        return None

def summarize(text, kind):
    if len(text)>MAX_INPUT:
        raise ValueError("Input too large")
    rows=[]
    if kind=="turbostat":
        header=None
        for n,line in enumerate(text.splitlines(),1):
            fields=line.split()
            if any(f in TURBO for f in fields) and not any(numeric(f) is not None for f in fields):
                header=fields
                continue
            if not header or len(fields)!=len(header):
                continue
            row=dict(zip(header,fields))
            # Only aggregate rows, or summary-only output without CPU column.
            if any(row.get(k,"-")!="-" for k in ("CPU","Core","Package","Die","Node")):
                continue
            values={k:numeric(row.get(k)) for k in TURBO if k in row}
            if any(v is not None for v in values.values()):
                rows.append((n,values))
        units=TURBO
    elif kind=="perfetto":
        reader=csv.DictReader(io.StringIO(text))
        if not reader.fieldnames or not {"metric","value"}.issubset(reader.fieldnames):
            raise ValueError("Expected metric,value CSV")
        for row in reader:
            k=row.get("metric")
            if k in PERFETTO:
                v=numeric(row.get("value"))
                if v is not None:
                    rows.append((reader.line_num,{k:v}))
        units=PERFETTO
    else:
        raise ValueError("Unknown trace format")
    metrics={}
    for k,unit in units.items():
        points=[(n,v[k]) for n,v in rows if v.get(k) is not None]
        if points:
            values=[v for _,v in points]
            metrics[k]={"unit":unit,"samples":len(values),"mean":mean(values),"min":min(values),"max":max(values),"evidence_lines":[n for n,_ in points[:20]]}
    if not metrics:
        raise ValueError("No supported aggregate metrics found")
    return {"format":kind,"metrics":metrics,"aggregation":"unweighted mean of supplied samples"}

def compare_metrics(baseline,candidate):
    if baseline["format"]!=candidate["format"]:
        raise ValueError("Formats differ")
    result=[]
    for k in sorted(baseline["metrics"].keys() & candidate["metrics"].keys()):
        a,b=baseline["metrics"][k],candidate["metrics"][k]
        delta=b["mean"]-a["mean"]
        result.append({"metric":k,"unit":a["unit"],"baseline":a["mean"],"candidate":b["mean"],"delta":delta,"relative_change_pct":100*delta/a["mean"] if a["mean"] else None})
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind",choices=["turbostat","perfetto"])
    p.add_argument("file",type=Path)
    p.add_argument("--baseline",type=Path)
    a=p.parse_args()
    def read(path):
        if path.stat().st_size>MAX_INPUT:
            raise ValueError("File too large")
        return summarize(path.read_text(),a.kind)
    result=read(a.file)
    if a.baseline:
        result["comparison"]=compare_metrics(read(a.baseline),result)
    print(json.dumps(result,indent=2))
