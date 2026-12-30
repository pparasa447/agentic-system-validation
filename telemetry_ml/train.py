"""Synthetic device telemetry benchmark. Run from the repository root."""

import argparse
import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import torch
from torch import nn
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import (
    auc,
    average_precision_score,
    confusion_matrix,
    precision_recall_curve,
    precision_recall_fscore_support,
)

COLS = ["fps", "frame_ms", "cpu_pct", "gpu_pct", "watts", "mhz", "temp_c"]
OUT = Path("telemetry_runs")


def simulate(seed=42, devices=18):
    rng = np.random.default_rng(seed)
    frames = []
    for device in range(devices):
        t = np.arange(240)
        load = 0.5 + 0.3 * np.sin(t / 16 + device) + rng.normal(0, 0.07, len(t))
        slow = np.zeros(len(t))
        for start in (42, 115, 190):
            slow[start : start + 15] = rng.uniform(0.45, 1.25)
        ms = 10 + 6 * load + slow * 5 + rng.normal(0, 1, len(t))
        signals = [
            1000 / ms,
            ms,
            20 + 45 * load + slow * 6,
            22 + 68 * load,
            6 + 13 * load + slow,
            1500 + 1200 * load - 440 * slow,
            40 + 32 * load + 10 * slow,
        ]
        x = np.stack(signals, axis=1) + rng.normal(size=(len(t), 7)) * [
            2,
            0.3,
            5,
            4,
            1,
            170,
            4,
        ]
        x[:, 2:4] = x[:, 2:4].clip(0, 100)
        x[rng.random(x.shape) < 0.015] = np.nan
        frames.append(
            pd.DataFrame(x, columns=COLS).assign(
                device=device, second=t, anomaly=(slow > 0).astype(int)
            )
        )
    return pd.concat(frames, ignore_index=True)


def features(rows):
    # One device in time order. Never backfill from future observations.
    x = rows[COLS].ffill()
    w = x.rolling(5, min_periods=1)
    return pd.concat(
        [
            x,
            x.diff().add_suffix("_per_s"),
            w.mean().add_suffix("_avg"),
            w.std(ddof=0).add_suffix("_std"),
        ],
        axis=1,
    )


def network(width):
    return nn.Sequential(
        nn.Linear(width, 16),
        nn.ReLU(),
        nn.Linear(16, 4),
        nn.Linear(4, 16),
        nn.ReLU(),
        nn.Linear(16, width),
    )


def fit_auto(x, dev):
    model = network(x.shape[1])
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)
    loss = nn.MSELoss()
    best = float("inf")
    for epoch in range(60):
        model.train()
        for batch in torch.utils.data.DataLoader(torch.Tensor(x), 64, shuffle=True):
            optimizer.zero_grad()
            loss(model(batch), batch).backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            v = torch.Tensor(dev)
            err = loss(model(v), v).item()
        if err < best - 1e-5:
            best, saved, state = (
                err,
                epoch,
                {k: v.clone() for k, v in model.state_dict().items()},
            )
        elif epoch - saved >= 5:
            break
    model.load_state_dict(state)
    return model.eval(), saved + 1


def scores(models, x, raw):
    with torch.no_grad():
        z = torch.Tensor(x)
        error = (models["autoencoder"](z) - z).square().mean(1).numpy()
    return {
        "autoencoder": error,
        "isolation": -models["isolation"].score_samples(x),
        "forest": models["forest"].predict_proba(raw)[:, 1],
    }


def threshold(y, s):
    p, r, cuts = precision_recall_curve(y, s)
    return float(cuts[np.argmax((2 * p * r / (p + r + 1e-12))[:-1])])


def evaluate(y, s, cut):
    pred = np.asarray(s) >= cut
    p, r, f, _ = precision_recall_fscore_support(
        y, pred, average="binary", zero_division=0
    )
    prec, rec, _ = precision_recall_curve(y, s)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return dict(
        precision=float(p),
        recall=float(r),
        f1=float(f),
        pr_auc=float(auc(rec, prec)),
        ap=float(average_precision_score(y, s)),
        fp=int(fp),
        fn=int(fn),
        tp=int(tp),
        tn=int(tn),
        threshold=cut,
    )


def train(out=OUT, track=False):
    torch.manual_seed(42)
    torch.set_num_threads(1)
    out.mkdir(exist_ok=True, parents=True)
    data = simulate()
    data.to_csv(out / "synthetic.csv", index=False)
    x = pd.concat([features(g) for _, g in data.groupby("device")])
    d, y = data.device, data.anomaly.to_numpy()
    fit, dev, cal, test = d < 10, d.between(10, 11), d.between(12, 14), d >= 15
    normal = fit & (y == 0)
    med = x[normal].median()
    scaler = StandardScaler().fit(x[normal].fillna(med))
    z = scaler.transform(x.fillna(med))
    grid = GridSearchCV(
        RandomForestClassifier(n_estimators=60, random_state=42),
        {"max_depth": [5, None], "min_samples_leaf": [1, 4]},
        scoring="average_precision",
        cv=GroupKFold(3),
    )
    # Forest needs no scaling. Native NaN handling keeps fold preprocessing independent.
    grid.fit(x[fit].to_numpy(), y[fit], groups=d[fit])
    auto, epoch = fit_auto(z[normal], z[dev & (y == 0)])
    models = dict(
        autoencoder=auto,
        forest=grid.best_estimator_,
        isolation=IsolationForest(random_state=42).fit(z[normal]),
    )

    def predict(mask):
        return scores(models, z[mask], x[mask].to_numpy())

    cuts = {k: threshold(y[cal], s) for k, s in predict(cal).items()}
    results = {k: evaluate(y[test], s, cuts[k]) for k, s in predict(test).items()}
    report = dict(seed=42, best_epoch=epoch, forest=grid.best_params_, metrics=results)
    (out / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    joblib.dump((models, med, scaler, cuts), out / "bundle.joblib")
    import matplotlib.pyplot as plt

    ax = (
        pd.DataFrame(results).T[["precision", "recall", "f1", "pr_auc"]].plot.bar(rot=0)
    )
    ax.set_title("Synthetic holdout by device")
    ax.figure.tight_layout()
    ax.figure.savefig(out / "comparison.png")
    plt.close(ax.figure)
    if track:
        import mlflow

        with mlflow.start_run():
            mlflow.log_params(dict(seed=42, best_epoch=epoch, **grid.best_params_))
            for name, metrics in results.items():
                mlflow.log_metrics({f"{name}_{k}": v for k, v in metrics.items()})
            mlflow.log_artifact(str(out / "comparison.png"))
    return report


def infer(bundle, rows):
    models, med, scaler, cuts = bundle
    x = features(rows).tail(1)
    s = scores(models, scaler.transform(x.fillna(med)), x.to_numpy())
    return {
        k: dict(score=float(v[0]), anomaly=bool(v[0] >= cuts[k])) for k, v in s.items()
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--track", action="store_true")
    print(train(track=parser.parse_args().track))
