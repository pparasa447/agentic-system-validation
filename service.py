"""Shared application service."""
from validation import analyze

def report(log, mode="rules"):
    if len(log) > 24000:
        raise ValueError("Log exceeds 24000 characters")
    if mode == "rules":
        return {"baseline": analyze(log)}
    if mode not in ("lexical", "semantic"):
        raise ValueError("Unknown mode")
    from agents import run_agents
    from ai_validation import ollama
    from knowledge import retrieve
    from semantic import semantic_retrieve
    return run_agents(log, lambda text, ctx: ollama(text, ctx, "qwen2.5:3b"), retriever=semantic_retrieve if mode=="semantic" else retrieve)
