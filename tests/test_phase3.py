import unittest
from knowledge import retrieve
from agents import run_agents
from mcp_server import classify_log, search_knowledge

class Phase3Tests(unittest.TestCase):
    def test_retrieval(self):
        self.assertEqual(retrieve("PCIe link timeout")[0]["id"], "pcie-01")
        self.assertEqual(retrieve("zzzzzz"), [])

    def test_workflow(self):
        def infer(log, context):
            self.assertEqual(context["retrieved_guidance"][0]["id"], "usb-01")
            return [{"line": 1, "cause": "Cable issue", "check": "Inspect cable"}]
        report = run_agents("USB disconnect", infer)
        self.assertEqual(report["plan"], ["usb"])
        self.assertEqual(report["ai_hypotheses"][0]["evidence"], "USB disconnect")

    def test_tools(self):
        self.assertEqual(classify_log("USB error")["findings"][0]["subsystem"], "usb")
        self.assertEqual(search_knowledge("Bluetooth pairing")[0]["id"], "bt-01")
        with self.assertRaises(ValueError):
            classify_log("x" * 24001)
