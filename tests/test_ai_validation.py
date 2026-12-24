import unittest
from ai_validation import verify, run

class AITests(unittest.TestCase):
    def test_evidence(self):
        result = verify("boot\nUSB error", [{"line": 2, "cause": "Cable issue", "check": "Inspect cable"}])
        self.assertEqual(result[0]["evidence"], "USB error")
        self.assertEqual(result[0]["status"], "unverified_hypothesis")

    def test_invalid(self):
        self.assertEqual(verify("boot", [{"line": 9}, {"line": True}, None]), [])

    def test_graph(self):
        result = run("USB error", lambda log, baseline: [{"line": 1, "cause": "Link issue", "check": "Inspect link"}])
        self.assertEqual(result["baseline"]["findings"][0]["subsystem"], "usb")
        self.assertEqual(len(result["ai_hypotheses"]), 1)

    def test_input_limit(self):
        with self.assertRaises(ValueError):
            run("x" * 24001, lambda *_: [])
