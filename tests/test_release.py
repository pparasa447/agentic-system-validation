import asyncio
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from benchmark import evaluate
from history import record, recent
from system_tools import collect
from validation import analyze

class ReleaseTests(unittest.TestCase):
    def test_benchmark(self):
        result = evaluate()
        self.assertEqual(result["cases"], 10)
        self.assertAlmostEqual(result["exact_match"], .9)
        self.assertAlmostEqual(result["recall"], 7/8)

    def test_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"runs.db"
            self.assertEqual(recent(path), [])
            record(path, "rules", {"baseline":analyze("USB error")})
            self.assertEqual(recent(path)[0]["findings"], 1)

    def test_allowlist(self):
        with self.assertRaises(ValueError):
            collect("arbitrary command")

    @patch("system_tools.platform.system", return_value="Darwin")
    def test_unsupported(self, _):
        self.assertEqual(collect("cpu")["status"], "unsupported_platform")

    def test_mcp_protocol(self):
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        import sys
        async def check():
            params = StdioServerParameters(command=sys.executable, args=[str(Path(__file__).resolve().parents[1]/"mcp_server.py")])
            async with stdio_client(params) as (reader, writer):
                async with ClientSession(reader, writer) as session:
                    await session.initialize()
                    tools = await session.list_tools()
                    self.assertIn("classify_log", {t.name for t in tools.tools})
                    result = await session.call_tool("classify_log", {"log":"USB error"})
                    self.assertFalse(result.isError)
        asyncio.run(asyncio.wait_for(check(), timeout=30))
