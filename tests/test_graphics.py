import unittest
from graphics import gfxinfo,surface_latency,report
from pathlib import Path

class GraphicsTests(unittest.TestCase):
    def test_fixture(self):
        root=Path(__file__).resolve().parents[1]/"sample_logs/graphics"
        r=report((root/"gfxinfo.txt").read_text(),(root/"surface_latency.txt").read_text())
        self.assertEqual(r["app_deadline_misses"],1)
        self.assertEqual(r["surface"]["long_present_intervals"],1)
        self.assertEqual(r["app_frames"][0]["submit_to_gpu_complete_ms"],4)
    def test_pending(self):
        r=surface_latency("16666667\n1 9223372036854775807 2\n")
        self.assertEqual(r["frames"],[])
        self.assertIsNone(r["observed_fps"])
    def test_missing(self):
        self.assertIsNone(gfxinfo("Flags,IntendedVsync,Vsync\n0,100,110")[0]["app_frame_ms"])
