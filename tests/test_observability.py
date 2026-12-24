import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from observability import investigate, compare, telemetry, power_delta, html_report

class ObservabilityTests(unittest.TestCase):
    def test_rag(self):
        seen=[]
        def infer(log,ctx,model):
            seen.extend(ctx["retrieved_guidance"])
            return [{"line":1,"cause":"possible USB issue","check":"inspect cable"}]
        result=investigate({"a":"USB error"},"lexical",infer,lambda log:["note"])
        self.assertEqual(seen,["note"])
        self.assertEqual(result["hypotheses"][0]["line"],1)

    def test_compare(self):
        self.assertEqual(compare({"a":"boot"},{"a":"USB error"})[0]["delta"],1)

    def test_html_escape(self):
        self.assertNotIn("<script>",html_report({"log":"<script>"}))

    def test_telemetry(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"class/powercap/intel-rapl:0"
            p.mkdir(parents=True)
            (p/"energy_uj").write_text("1000000")
            self.assertEqual(telemetry(root)["rapl"][0]["energy_uj"],1000000)

    def test_power_wrap(self):
        a={"timestamp":1,"rapl":[{"domain":"x","energy_uj":9000000,"max_energy_range_uj":10000000}]}
        b={"timestamp":2,"rapl":[{"domain":"x","energy_uj":1000000,"max_energy_range_uj":10000000}]}
        self.assertEqual(power_delta(a,b)[0]["average_watts"],2)
