"""Bounded multi-source correlation and evidence-linked hypothesis prioritization."""
import argparse
import json
import re
from datetime import datetime
from pathlib import Path
from validation import analyze
from ai_validation import ollama, verify

LIMIT = 12000
MAX_INPUT = 8_000_000
EXTRA = {
    "power": r"rapl.*(?:limit exceeded|power limit throttling)|dvfs.*(?:timeout|failed)",
    "thermal": r"thermal.*(?:throttl|critical temperature)",
    "gpu": r"(?:i915|xe|drm|gpu).*(?:hang|reset failed|engine timeout)",
    "performance": r"(?:frame deadline missed|benchmark regression|throughput regression)",
}

def chunks(lines, limit=LIMIT):
    if limit < 2:
        raise ValueError("Invalid chunk limit")
    batch, size, start = [], 0, 1
    for number, line in enumerate(lines, 1):
        if len(line)+1 > limit:
            raise ValueError(f"Line {number} exceeds chunk limit")
        if batch and size+len(line)+1 > limit:
            yield start, batch
            batch, size, start = [], 0, number
        batch.append(line)
        size += len(line)+1
    if batch:
        yield start, batch

def timestamp(line):
    token = line.split(maxsplit=1)[0] if line.strip() else ""
    try:
        if re.fullmatch(r"\d{10}(?:\.\d+)?", token):
            return float(token)
        dt = datetime.fromisoformat(token.replace("Z","+00:00"))
        return dt.timestamp() if dt.tzinfo else None
    except (ValueError, OverflowError, OSError):
        return None

def correlate(events, window=10, limit=1000):
    ordered = sorted((e for e in events if e["timestamp"] is not None), key=lambda e:e["timestamp"])
    links = []
    for i, a in enumerate(ordered):
        # Bound work even for dense timestamp bursts.
        for b in ordered[i+1:i+65]:
            if b["timestamp"]-a["timestamp"] > window:
                break
            if a["source"] != b["source"] and a["subsystem"] != b["subsystem"]:
                links.append({"first":a["id"],"second":b["id"],"delta_seconds":round(b["timestamp"]-a["timestamp"],3),"status":"temporal_association_only"})
                if len(links)>=limit:
                    return links
    return links

def analyze_sources(sources, infer=None, max_ai_chunks=8):
    if sum(len(text) for text in sources.values()) > MAX_INPUT:
        raise ValueError("Combined input exceeds 8 million characters")
    if not 0 <= max_ai_chunks <= 32:
        raise ValueError("Invalid AI chunk budget")
    events, hypotheses, errors = [], [], []
    used = skipped = total = 0
    for source, text in sources.items():
        for start, lines in chunks(text.splitlines()):
            total += 1
            log = "\n".join(lines)
            findings = analyze(log)["findings"]
            for i,line in enumerate(lines,1):
                for subsystem,pattern in EXTRA.items():
                    if re.search(pattern,line,re.I):
                        findings.append({"line":i,"subsystem":subsystem,"evidence":line})
            local = {}
            for f in findings:
                n = f["line"]
                event = {"id":f"{source}:{start+n-1}:{f['subsystem']}","source":source,"line":start+n-1,"subsystem":f["subsystem"],"evidence":f["evidence"],"timestamp":timestamp(lines[n-1])}
                events.append(event)
                local.setdefault(n,[]).append(event)
            if infer is None or not findings:
                continue
            if used >= max_ai_chunks:
                skipped += 1
                continue
            used += 1
            try:
                proposals = verify(log,infer(log,{"findings":findings}))
            except (OSError,ValueError,KeyError,TypeError,RuntimeError) as exc:
                errors.append({"source":source,"chunk_start":start,"error_type":type(exc).__name__})
                continue
            for h in proposals:
                n=h["line"]
                hypotheses.append({**h,"source":source,"line":start+n-1,"event_ids":[e["id"] for e in local.get(n,[])]})
    links = correlate(events)
    linked = {link[k] for link in links for k in ("first","second")}
    for h in hypotheses:
        h["priority_score"] = int(bool(h["event_ids"])) + int(any(i in linked for i in h["event_ids"]))
        h["ranking_basis"] = "rule evidence and temporal association; not probability or causal proof"
    hypotheses.sort(key=lambda h:-h["priority_score"])
    return {"events":events,"correlations":links,"hypotheses":hypotheses,"chunks":total,"ai_chunks_attempted":used,"ai_chunks_skipped_budget":skipped,"ai_errors":errors}

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files",nargs="+",type=Path)
    parser.add_argument("--ai",action="store_true")
    parser.add_argument("--model",default="qwen2.5:3b")
    parser.add_argument("--max-ai-chunks",type=int,default=8)
    args=parser.parse_args()
    if sum(p.stat().st_size for p in args.files)>MAX_INPUT:
        parser.error("Combined files exceed 8 MB")
    sources={str(p):p.read_text(encoding="utf-8",errors="replace") for p in args.files}
    print(json.dumps(analyze_sources(sources, (lambda log,ctx:ollama(log,ctx,args.model)) if args.ai else None,args.max_ai_chunks),indent=2))
