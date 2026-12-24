import unittest
from frame_lifecycle import reconstruct,percentiles,power_rca
import json
from pathlib import Path
class LifecycleTests(unittest.TestCase):
    def test_fixture(self):
        data=json.loads((Path(__file__).resolve().parents[1]/"sample_logs/graphics/lifecycle.json").read_text())
        r=reconstruct(**data)
        self.assertEqual(len(r["displays"]),2)
        self.assertEqual(r["frames"][0]["missing_stages"],[])
        self.assertEqual(r["frames"][0]["app_to_display_end_ms"],16.666667)
        self.assertEqual(len(r["frames"][1]["missing_stages"]),8)
    def test_ambiguous(self):
        a={"ts":1,"dur":2,"display_frame_token":1,"surface_frame_token":2}
        d={**a,"surface_frame_token":0}
        self.assertIsNone(reconstruct([a,d,d])["frames"][0]["app_to_display_end_ms"])
    def test_percentiles(self):
        self.assertEqual(percentiles([1,2,3,4])["p95"],4)
        self.assertIsNone(percentiles([])["p50"])
    def test_rca(self):
        r=power_rca({"displays":{}},infer=lambda log,ctx,model:[{"line":1,"cause":"possible load","check":"inspect trace"}])
        self.assertEqual(r["hypotheses"][0]["status"],"unverified_hypothesis")
