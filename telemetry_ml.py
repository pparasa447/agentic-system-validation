"""Window-level anomaly detection for normalized system performance telemetry."""
import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import average_precision_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent
FEATURES = ["cpu_busy_pct", "gpu_busy_pct", "cpu_mhz", "package_watt",
            "temperature_c", "frame_duration_ms"]
WINDOW = 12
STRIDE = 6


def demo_data(seed=42):
    """Original synthetic telemetry. Each run belongs permanently to one partition."""
    rng = np.random.default_rng(seed)
    rows = []
    for run in range(36):
        partition = "train" if run < 18 else "validation" if run < 24 else "test"
        load = rng.uniform(.25, .75)
        for t in range(96):
            busy = np.clip(100*load + 8*np.sin(t/9) + rng.normal(0, 4), 0, 100)
            gpu = np.clip(busy * .8 + rng.normal(0, 4), 0, 100)
            values = np.array([busy, gpu, 1500 + 19*busy, 5+.28*busy,
                               42+.36*busy, 12+.05*busy]) + rng.normal(0, [1,1,50,.6,.7,.6])
            values[:2] = np.clip(values[:2], 0, 100)
            values[2:] = np.maximum(values[2:], 0)
            anomaly = partition == "test" and run % 3 != 0 and 38 <= t < 65
            if anomaly:
                if run % 3 == 1:  # thermal/power constraint with rising frame time
                    values += [5, 0, -950, -5, 20, 17]
                else:  # graphics stall, low GPU utilization and missed deadlines
                    values += [0, -18, 0, 0, 0, 32]
                values[:2] = np.clip(values[:2], 0, 100)
                values[2:] = np.maximum(values[2:], 0)
            rows.append(dict(run_id=f"run-{run:02}", partition=partition, timestamp_s=t,
                             anomaly=int(anomaly), **dict(zip(FEATURES, values))))
    return pd.DataFrame(rows)


def windows(df, training=True):
    required = ["run_id", "timestamp_s", *FEATURES]
    if training:
        required += ["partition", "anomaly"]
    if not set(required).issubset(df.columns) or df[required].isna().any().any():
        raise ValueError("Missing required telemetry columns or null values")
    if not np.isfinite(df[["timestamp_s", *FEATURES]].to_numpy(dtype=float)).all():
        raise ValueError("Telemetry must be finite numeric values")
    record, samples = [], []
    for run_id, run in df.groupby("run_id"):
        run = run.sort_values("timestamp_s")
        ts = run.timestamp_s.to_numpy()
        if len(ts) < WINDOW or not np.allclose(np.diff(ts), 1):
            raise ValueError("Each run needs at least 12 equally spaced one-second samples; no gaps")
        if training and (run.partition.nunique() != 1 or not set(run.anomaly).issubset({0, 1})):
            raise ValueError("A run cannot cross partitions; anomaly must be binary")
        for i in range(0, len(run)-WINDOW+1, STRIDE):
            block = run.iloc[i:i+WINDOW]
            samples.append(block[FEATURES].to_numpy(dtype=float))
            row = {"run_id": run_id, "start_s": float(ts[i]), "end_s": float(ts[i+WINDOW-1])}
            if training:
                row.update(partition=run.partition.iloc[0], anomaly=int(block.anomaly.max()))
            record.append(row)
    if not samples:
        raise ValueError("No complete windows")
    return np.stack(samples), pd.DataFrame(record)


def autoencoder():
    import torch.nn as nn
    width = WINDOW * len(FEATURES)
    return nn.Sequential(nn.Flatten(), nn.Linear(width, 48), nn.ReLU(),
                         nn.Linear(48, 12), nn.ReLU(), nn.Linear(12, 48),
                         nn.ReLU(), nn.Linear(48, width), nn.Unflatten(1, (WINDOW, len(FEATURES))))


def fit_deep(x, epochs=35):
    import torch
    from torch.utils.data import DataLoader, TensorDataset
    torch.manual_seed(42)
    torch.set_num_threads(1)
    model = autoencoder()
    optimizer = torch.optim.AdamW(model.parameters(), lr=.003)
    loader = DataLoader(TensorDataset(torch.tensor(x, dtype=torch.float32)), batch_size=32,
                        shuffle=True, generator=torch.Generator().manual_seed(42))
    loss_fn = torch.nn.MSELoss()
    losses = []
    for _ in range(epochs):
        total = 0.
        for (batch,) in loader:
            optimizer.zero_grad()
            loss = loss_fn(model(batch), batch)
            loss.backward()
            optimizer.step()
            total += float(loss.detach()) * len(batch)
        losses.append(total/len(x))
    return model.eval(), losses


def reconstruction(model, x):
    import torch
    with torch.no_grad():
        tensor = torch.tensor(x, dtype=torch.float32)
        errors = ((model(tensor) - tensor)**2).mean(dim=1).numpy()
    return errors.mean(axis=1), errors


def assessment(y, scores, threshold):
    pred = scores > threshold
    return {"threshold": float(threshold), "f1": float(f1_score(y, pred, zero_division=0)),
            "roc_auc": float(roc_auc_score(y, scores)), "average_precision": float(average_precision_score(y, scores)),
            "confusion_matrix": confusion_matrix(y, pred, labels=[0, 1]).tolist()}


def train(out, csv=None, deep=False):
    x, meta = windows(pd.read_csv(csv) if csv else demo_data())
    tr, va, te = (meta.partition.eq(p).to_numpy() for p in ("train", "validation", "test"))
    if not (tr | va | te).all() or not all(m.any() for m in (tr, va, te)):
        raise ValueError("Require train, validation and test partitions")
    if meta.loc[tr | va, "anomaly"].any() or set(meta.loc[te, "anomaly"]) != {0,1}:
        raise ValueError("Train/validation must be normal; test must have both classes")
    scaler = StandardScaler().fit(x[tr].reshape(-1,len(FEATURES)))
    z = scaler.transform(x.reshape(-1,len(FEATURES))).reshape(x.shape)
    flat = z.reshape(len(z), -1)
    forest = IsolationForest(n_estimators=150, random_state=42, n_jobs=1).fit(flat[tr])
    scores = -forest.score_samples(flat)
    threshold = float(np.quantile(scores[va], .95))
    meta["isolation_score"] = scores
    meta["isolation_flag"] = scores > threshold
    report = {"source": "synthetic" if csv is None else "operator supplied CSV",
              "features": FEATURES, "window_samples": WINDOW, "stride_samples": STRIDE,
              "partition_runs": meta.groupby("partition").run_id.nunique().to_dict(),
              "test_windows": int(te.sum()), "isolation_forest": assessment(meta.anomaly[te], scores[te], threshold)}
    out.mkdir(parents=True, exist_ok=True)
    joblib.dump({"scaler": scaler, "forest": forest, "threshold": threshold}, out/"telemetry.joblib")
    if deep:
        import torch
        net, losses = fit_deep(z[tr])
        scores, errors = reconstruction(net, z)
        threshold = float(np.quantile(scores[va], .95))
        meta["autoencoder_score"] = scores
        meta["autoencoder_flag"] = scores > threshold
        meta["largest_reconstruction_error"] = [FEATURES[i] for i in errors.argmax(axis=1)]
        report["autoencoder"] = assessment(meta.anomaly[te], scores[te], threshold)
        report["training_loss"] = losses
        torch.save({"state":net.state_dict(), "threshold":threshold}, out/"telemetry.pt")
    meta.to_csv(out/"window_scores.csv", index=False)
    (out/"metrics.json").write_text(json.dumps(report, indent=2))
    return report


def predict(csv, out, deep=False):
    x, meta = windows(pd.read_csv(csv), training=False)
    artifact = joblib.load(out/"telemetry.joblib")
    z = artifact["scaler"].transform(x.reshape(-1,len(FEATURES))).reshape(x.shape)
    meta["isolation_score"] = -artifact["forest"].score_samples(z.reshape(len(z),-1))
    meta["isolation_flag"] = meta.isolation_score > artifact["threshold"]
    if deep:
        import torch
        ckpt = torch.load(out/"telemetry.pt", map_location="cpu", weights_only=True)
        model = autoencoder().eval()
        model.load_state_dict(ckpt["state"])
        scores, errors = reconstruction(model,z)
        meta["autoencoder_score"] = scores
        meta["autoencoder_flag"] = scores > ckpt["threshold"]
        meta["largest_reconstruction_error"] = [FEATURES[i] for i in errors.argmax(axis=1)]
    return meta


def plot(out, run_id):
    import matplotlib.pyplot as plt
    data = pd.read_csv(out/"window_scores.csv")
    data = data[data.run_id == run_id]
    if data.empty:
        raise ValueError("Run not found")
    fig, ax = plt.subplots(figsize=(9,4))
    ax.plot(data.end_s, data.isolation_score, label="Isolation Forest")
    ax.set(xlabel="Window end (seconds)", ylabel="Isolation score", title=f"Anomaly trend: {run_id}")
    ax.legend(loc="upper left")
    if "autoencoder_score" in data:
        right = ax.twinx()
        right.plot(data.end_s, data.autoencoder_score, color="darkorange", label="Reconstruction MSE")
        right.set_ylabel("Reconstruction MSE")
        right.legend(loc="upper right")
    fig.tight_layout()
    fig.savefig(out/"trend.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--artifacts", type=Path, default=ROOT/"ml_artifacts")
    p.add_argument("--csv", type=Path, help="Training CSV with explicit partitions and labels")
    p.add_argument("--predict", type=Path, help="CSV with run_id,timestamp_s and feature columns")
    p.add_argument("--deep", action="store_true")
    p.add_argument("--plot", help="Plot window scores for run ID after training")
    args = p.parse_args()
    if args.predict:
        print(predict(args.predict,args.artifacts,args.deep).to_json(orient="records",indent=2))
    else:
        print(json.dumps(train(args.artifacts,args.csv,args.deep), indent=2))
        if args.plot:
            plot(args.artifacts,args.plot)
