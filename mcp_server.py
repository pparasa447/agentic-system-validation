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

if __name__ == "__main__":
    server.run(transport="stdio")
