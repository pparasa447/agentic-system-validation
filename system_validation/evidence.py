"""Shared evidence records and bounded model context."""
import json
def record(domain, source, payload):
    return {"domain":domain,"source":source,"payload":payload}
def context_lines(records):
    return "\n".join(json.dumps({"id":i+1,**r},ensure_ascii=False,default=str)[:1800] for i,r in enumerate(records[:12]))
