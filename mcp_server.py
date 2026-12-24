"""Read-only MCP tools for local diagnostic clients."""
from mcp.server.fastmcp import FastMCP
from knowledge import retrieve
from validation import analyze

server = FastMCP("System Validation")

@server.tool()
def classify_log(log: str) -> dict:
    """Classify supplied log text; never execute commands."""
    if len(log) > 24000:
        raise ValueError("Log too large")
    return analyze(log)

@server.tool()
def search_knowledge(query: str) -> list[dict]:
    """Retrieve relevant diagnostic guidance."""
    return retrieve(query)

from native_trace import per_cpu, align
from trace_metrics import summarize

@server.tool()
def analyze_turbostat(text: str) -> dict:
    """Analyze supplied aggregate and per-CPU turbostat text; no file access."""
    return {"aggregate":summarize(text,"turbostat"),"per_cpu":per_cpu(text)}

@server.tool()
def analyze_perfetto_export(text: str) -> dict:
    """Analyze normalized Perfetto CSV supplied by the client."""
    return summarize(text,"perfetto")

@server.tool()
def correlate_telemetry(events: list[dict], offsets: dict[str,float]) -> dict:
    """Correlate supplied events using explicit clock offsets in seconds."""
    if len(events)>1000:
        raise ValueError("Too many events")
    return align(events,offsets)

from graphics import report as graphics_report

@server.tool()
def analyze_graphics(gfxinfo_text: str, surface_latency_text: str) -> dict:
    """Analyze supplied Android frame timing exports without device access."""
    return graphics_report(gfxinfo_text,surface_latency_text)

if __name__ == "__main__":
    server.run(transport="stdio")
