import unittest
from types import SimpleNamespace
from native_trace import query_trace, per_cpu, align, investigate_metrics, QUERIES

class NativeTests(unittest.TestCase):
    def test_queries(self):
        class Fake:
            def query(self,sql):
                if "gpu_slice" in sql:
                    raise RuntimeError("missing")
                return [SimpleNamespace(cpu=0)]
        r=query_trace(Fake())
        self.assertEqual(set(r),set(QUERIES))
        self.assertEqual(r["gpu_render"]["status"],"unavailable")
        self.assertEqual(r["scheduling"]["rows"],[{"cpu":0}])
    def test_cpu(self):
        r=per_cpu("CPU Busy%\n- 99\n0 20\n1 40\n0 30")
        self.assertEqual(r["0"]["Busy%"]["mean"],25)
        self.assertEqual(r["1"]["Busy%"]["mean"],40)
    def test_align(self):
        r=align([{"source":"a","timestamp":1,"subsystem":"gpu"},{"source":"b","timestamp":101,"subsystem":"power"},{"source":"c","timestamp":1,"subsystem":"wifi"}],{"a":100,"b":0})
        self.assertEqual(len(r["correlations"]),1)
        self.assertEqual(r["unaligned_count"],1)
    def test_rca(self):
        r=investigate_metrics({"power":{"mean":12}},lambda log,ctx,model:[{"line":1,"cause":"possible load","check":"compare workload"}])
        self.assertEqual(r["hypotheses"][0]["status"],"unverified_hypothesis")
