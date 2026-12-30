import joblib
import pandas as pd
from fastapi.testclient import TestClient
from . import api
from .train import COLS, features, simulate, train, infer, evaluate


def test_causal():
    x = simulate(devices=1)
    pd.testing.assert_frame_equal(features(x).iloc[:50], features(x.iloc[:50]))
    assert features(x).shape == (240, 28)


def test_counts():
    m = evaluate([0, 1, 1, 0], [0, 0.8, 0.2, 0.7], 0.5)
    assert m["fp"] == m["fn"] == 1 and m["f1"] == 0.5


def test_serving(tmp_path):
    report = train(tmp_path)
    b = joblib.load(tmp_path / "bundle.joblib")
    api.app.dependency_overrides[api.bundle] = lambda: b
    try:
        client = TestClient(api.app)
        frame = simulate().query("device == 15")[COLS].ffill().dropna()
        window = frame.tail(5).to_dict("records")
        result = client.post("/score", json={"samples": window})
        assert result.json() == infer(b, frame)
        assert set(result.json()) == set(report["metrics"])
        window[0]["cpu_pct"] = 120
        assert client.post("/score", json={"samples": window}).status_code == 422
    finally:
        api.app.dependency_overrides.clear()


def test_event_boundaries():
    from .stress import incident_metrics, interval

    assert incident_metrics([1, 1, 0, 0, 1], [0, 1, 0, 1, 0]) == (2, [1], 1)
    assert incident_metrics([0, 1], [0, 1]) == (1, [0], 0)
    assert interval([[1, 0, 0]] * 4) == [1, 1]
