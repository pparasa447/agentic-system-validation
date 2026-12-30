# Detecting slowdowns in synthetic device telemetry

Independent portfolio experiment inspired by performance triage. All traces are generated locally. No employer logs, internal benchmarks or deployment claims. The module runs separately from the main validation pipeline.

## Run from the repository root

Use Python 3.12 in a fresh environment.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r telemetry_ml/requirements.txt
python -m pytest telemetry_ml/checks.py -q
python -m telemetry_ml.train
python -m streamlit run telemetry_ml/dashboard.py
```

On macOS use the default PyPI index for torch. The run writes synthetic.csv, comparison.json, comparison.png and bundle.joblib under telemetry_runs/. Only load locally generated bundles. Restart the API after retraining. Open demo.ipynb in a Jupyter environment with the same dependencies for a walkthrough.

Optional MLflow tracking with the included skinny client and a local file store

```bash
MLFLOW_ALLOW_FILE_STORE=true MLFLOW_TRACKING_URI="file://$PWD/mlruns" python -m telemetry_ml.train --track
```

Alternatively set MLFLOW_TRACKING_URI to an MLflow tracking server.

## Inference

Run `uvicorn telemetry_ml.api:app` locally after training or build the standalone CPU image.

```bash
docker build -f telemetry_ml/Dockerfile -t telemetry-api .
docker run --rm -p 127.0.0.1:8000:8000 telemetry-api
```

POST /score accepts 5 to 300 consecutive readings from one device, oldest first at one-second intervals. The caller ensures ordering and cadence. The service requires complete readings and scores the final sample. The offline pipeline also handles missing values.

```python
import httpx
from telemetry_ml.train import simulate, COLS
rows = simulate().query("device == 15")[COLS].ffill().iloc[46:51]
print(httpx.post("http://127.0.0.1:8000/score",
                 json={"samples": rows.to_dict("records")}, timeout=30).json())
```

## Experiment and interview notes

Each of 18 simulated devices has 240 samples. Three 15-second events per device increase frame time and temperature and reduce frequency. Labels describe the injected intervals. Five-second trailing statistics, first differences and raw readings yield 28 features. Forward filling resets per device. The forest handles remaining NaNs directly. For the other models, training-normal medians and standardization handle missing values and scale.

- Devices 0–9 train the models. Random forest uses both labels and three-fold grouped GridSearchCV optimizing average precision. Isolation Forest and the PyTorch 28–16–4–16–28 autoencoder see only normal training samples.
- Devices 10–11 provide normal validation MSE for Adam training with early stopping. Devices 12–14 select each model's F1-maximizing threshold. Higher scores mean greater anomaly likelihood. Reconstruction MSE and negative isolation scores are uncalibrated.
- Devices 15–17 provide 720 held-out readings including 135 anomalous samples. PR area uses trapezoidal integration. Average precision uses stepwise weighting.

### Example run on CPU with seed 42

| Model | F1 | PR area | False alarms | Misses |
|---|---:|---:|---:|---:|
| Random forest | 0.941 | 0.986 | 0 | 15 |
| Autoencoder | 0.803 | 0.894 | 14 | 35 |
| Isolation Forest | 0.618 | 0.538 | 53 | 51 |

See example.json for exact scores. The supervised model learns the simulator's repeated slowdown signature. All devices share one generator and event schedule. Time and device ID are excluded, but nearby readings are correlated. These are per-reading results. They cannot establish incident detection rates or performance on real devices. Library versions may affect reproduction.

For a follow-up experiment, vary event shapes and test on unseen workloads. Measure alert delay, false alarms per hour and missed incidents. An alert alone cannot identify root cause. Compare matched builds and inspect traces before attributing a slowdown to a code change.

## Stress test and uncertainty

Run `python -m telemetry_ml.stress` after training. See [example output](stress_example.json). A fresh seed generates 24 devices with 72 events over 1.6 device-hours. The second pass adds 8 degrees Celsius to the sensor readings while keeping underlying events, missingness, models and thresholds fixed. This simulates a sensor offset. It does not model the physics of thermal throttling.

| Detector | F1 original / shifted | Events hit original / shifted | False starts per hour original / shifted |
|---|---:|---:|---:|
| Forest | .936 / .940 | 72 / 72 | 7.50 / 8.13 |
| Autoencoder | .770 / .815 | 72 / 72 | 43.13 / 76.25 |
| Isolation Forest | .634 / .666 | 70 / 70 | 142.50 / 176.88 |

An event is hit if any alarm is active during it. Median delay uses only detected events, including zero for an alarm already active at onset. A false start is an alarm rising outside an event. A persistent alarm can therefore inflate event coverage. Read these alongside per-second precision and recall.

The autoencoder's F1 improves even as false starts increase. A deployment decision should include an alert budget. Try requiring two consecutive positives and measure how many extra seconds that costs. Tune on calibration devices before evaluating on fresh data.

The 95% percentile intervals resample 24 whole device traces with replacement 1,000 times and recompute pooled F1. This preserves within-device dependence. They measure simulator sampling variability conditional on one fitted model. To compare conditions statistically, bootstrap the paired difference using identical device draws.
