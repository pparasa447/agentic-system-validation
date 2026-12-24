"""Small local lexical retrieval baseline; no external services."""
import json
import re
from pathlib import Path

def retrieve(query: str, limit: int = 3) -> list[dict]:
    if len(query) > 24000:
        raise ValueError("Query too large")
    docs = json.loads(Path(__file__).with_name("knowledge_base.json").read_text())
    tokens = set(re.findall(r"\w+", query.lower()))
    ranked = [(len(tokens & set(re.findall(r"\w+", d["text"].lower()))), d) for d in docs]
    ranked.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    return [d for score, d in ranked if score > 0][:max(0, min(limit, 5))]
