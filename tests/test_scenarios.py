import json
import unittest
from scenario_benchmark import evaluate, ROOT
from replay_logs import replay

class ScenarioTests(unittest.TestCase):
    def test_scenarios(self):
        self.assertEqual(evaluate()["exact_match"], 1.0)

    def test_fixture_metadata(self):
        for case in json.loads((ROOT / "manifest.json").read_text()):
            log = (ROOT / case["file"]).read_text()
            self.assertEqual(len(log.splitlines()), case["line_count"])
            self.assertLessEqual(len(log), 24000)
            self.assertEqual(case["origin"], "synthetic")

    def test_replay_line_reference(self):
        output = []
        replay(["boot\n", "USB disconnect\n"], 0, output.append)
        self.assertEqual(json.loads(output[-1])["line"], 2)
