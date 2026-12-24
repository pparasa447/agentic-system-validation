import unittest
from trace_metrics import summarize,compare_metrics

class TraceMetricsTests(unittest.TestCase):
    def test_aggregate_only(self):
        r=summarize("CPU Busy% PkgWatt\n- 20 8\n0 99 99\nCPU Busy% PkgWatt\n- 40 12","turbostat")
        self.assertEqual(r["metrics"]["PkgWatt"]["mean"],10)
        self.assertEqual(r["metrics"]["PkgWatt"]["evidence_lines"],[2,5])
    def test_perfetto(self):
        r=summarize("metric,value\nframe_duration_ms,12\nframe_duration_ms,24\nframe_duration_ms,nan","perfetto")
        self.assertEqual(r["metrics"]["frame_duration_ms"]["mean"],18)
    def test_compare_zero(self):
        a=summarize("metric,value\ncpu_busy_pct,0","perfetto")
        b=summarize("metric,value\ncpu_busy_pct,10","perfetto")
        self.assertIsNone(compare_metrics(a,b)[0]["relative_change_pct"])
    def test_invalid(self):
        with self.assertRaises(ValueError):
            summarize("garbage","perfetto")
