import unittest
from unittest.mock import patch, MagicMock
from tempfile import TemporaryDirectory
from pathlib import Path
from advanced import chunks, analyze_sources, timestamp
from capture_logs import capture

class AdvancedTests(unittest.TestCase):
    def test_chunk_offsets(self):
        self.assertEqual(list(chunks(["abc","def","ghi"],8)),[(1,["abc","def"]),(3,["ghi"])])
        with self.assertRaises(ValueError):
            list(chunks(["x"*9],8))

    def test_large_log(self):
        report=analyze_sources({"kernel":"boot complete\n"*10000+"USB disconnect"})
        self.assertGreater(report["chunks"],1)
        self.assertEqual(report["events"][0]["line"],10001)

    def test_correlation_and_ranking(self):
        sources={"kernel":"2026-01-01T09:00:04Z thermal throttling active","android":"2026-01-01T09:00:05Z frame deadline missed"}
        report=analyze_sources(sources,lambda log,ctx:[{"line":1,"cause":"possible thermal constraint","check":"compare telemetry"}])
        self.assertEqual(len(report["correlations"]),1)
        self.assertEqual(report["hypotheses"][0]["priority_score"],2)
        self.assertEqual(report["hypotheses"][0]["status"],"unverified_hypothesis")

    def test_budget_and_invalid_reference(self):
        report=analyze_sources({"a":"USB error","b":"USB error"},lambda log,ctx:[{"line":99,"cause":"x","check":"y"}],1)
        self.assertEqual(report["ai_chunks_skipped_budget"],1)
        self.assertEqual(report["hypotheses"],[])

    def test_timestamps(self):
        self.assertEqual(timestamp("1767258005.000 message"),timestamp("2026-01-01T09:00:05Z message"))
        self.assertIsNone(timestamp("2026-01-01T09:00:05 message"))

    @patch("capture_logs.subprocess.Popen")
    def test_capture(self,popen):
        popen.return_value.__enter__.return_value.wait.return_value=0
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/"capture.log"
            capture("android",path,1)
            self.assertEqual(popen.call_args.args[0][0],"adb")
            with self.assertRaises(FileExistsError):
                capture("android",path,1)
