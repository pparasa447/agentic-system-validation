import tempfile
import unittest
import importlib.util

if any(importlib.util.find_spec(pkg) is None for pkg in ('numpy', 'pandas', 'sklearn', 'joblib')):
    raise unittest.SkipTest('Install requirements-ml.txt for optional ML tests')
from pathlib import Path
from telemetry_ml import demo_data, windows, train, predict

class TelemetryTest(unittest.TestCase):
    def test_group_split_and_inference(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            data = demo_data()
            self.assertTrue((data.groupby("run_id").partition.nunique() == 1).all())
            report = train(out)
            self.assertEqual(report["partition_runs"], {"train":18,"validation":6,"test":12})
            path = out/"inference.csv"
            data[data.run_id == "run-24"].drop(columns=["partition","anomaly"]).to_csv(path,index=False)
            result = predict(path,out)
            self.assertEqual(len(result), 15)
            self.assertTrue(result.isolation_score.notna().all())
    def test_gap_rejected(self):
        data = demo_data().query("run_id == 'run-24'").iloc[1:].drop(index=40,errors="ignore")
        data = data.drop(data.index[10])
        with self.assertRaises(ValueError):
            windows(data)

if __name__ == "__main__":
    unittest.main()

class DeepTest(unittest.TestCase):
    @unittest.skipUnless(__import__("importlib.util").util.find_spec("torch"), "optional PyTorch")
    def test_autoencoder_training_and_reload(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            report = train(out, deep=True)
            self.assertIn("autoencoder",report)
            test = demo_data().query("run_id == 'run-25'").drop(columns=["partition","anomaly"])
            path = out/"test.csv"
            test.to_csv(path,index=False)
            self.assertTrue(predict(path,out,deep=True).autoencoder_score.notna().all())
