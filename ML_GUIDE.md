# Performance telemetry anomaly detection

This independent ML diagnostic consumes normalized one-second windows of CPU/GPU utilization, CPU frequency, package power, temperature and frame duration. It complements the existing rule, trace and RAG systems without replacing their evidence or asserting root cause.

    pip install -r requirements-ml.txt
    python -m unittest discover -s ml_tests -v
    python telemetry_ml.py --plot run-25
    pip install -r requirements-deep.txt
    python telemetry_ml.py --deep --artifacts ml_artifacts/deep --plot run-25

NumPy constructs overlapping 12-sample windows at stride six. Pandas validates numeric values and run boundaries. A deterministic synthetic dataset contains 18 normal training runs, six normal validation runs and 12 held-out test runs with both normal and injected graphics/power anomalies. StandardScaler is fitted on normal training rows only. Isolation Forest learns a classical unsupervised scoring baseline. The optional PyTorch nonlinear autoencoder learns a 12-dimensional latent representation of 72 time-ordered inputs, using AdamW, MSE, mini-batches and backpropagation; reconstruction error is scored per window and feature. Both thresholds are the 95th percentile on normal validation windows, never fitted on test anomalies.

Output includes JSON F1, ROC AUC, average precision and confusion matrix, CSV per-window scores and optional PNG trend visualization. The largest reconstruction-error feature is an investigation hint, not root cause. Fixed one-second cadence and explicit metric units are required; do not interpolate missing samples silently.

Training CSV: run_id,partition,timestamp_s,anomaly,cpu_busy_pct,gpu_busy_pct,cpu_mhz,package_watt,temperature_c,frame_duration_ms. Partition is train, validation or test; anomaly is 0 or 1. No run may cross partitions. Training/validation are normal only, test includes both classes. For inference omit partition and anomaly, and run `python telemetry_ml.py --predict normalized.csv`. Use --deep with the matching deep artifacts directory for reconstruction scoring.

Only use trusted local artifacts: joblib loading can execute code. Use sanitized telemetry and do not publish captures or learned models without review. Existing Perfetto/turbostat parsers provide summaries rather than synchronized one-second rows; collect aligned, appropriately sampled metrics and export to the explicit CSV schema first. No automatic capture or thermal causality is claimed. Synthetic scores are demonstrations; validate on independently labeled device/workload runs before use.
