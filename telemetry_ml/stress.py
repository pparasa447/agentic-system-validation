"""Frozen-model sensitivity analysis on independent synthetic devices."""

import json
import joblib
import numpy as np
import pandas as pd
from .train import OUT, simulate, features, scores, evaluate


def incident_metrics(y, predicted):
    # Count delays from onset. A continuous alarm spanning two events
    # counts as active during both. False starts count rising edges only.
    y = np.asarray(y, dtype=bool)
    predicted = np.asarray(predicted, dtype=bool)
    edges = np.diff(np.r_[0, y, 0])
    starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0]
    delays = []
    for a, b in zip(starts, ends):
        hits = np.flatnonzero(predicted[a:b])
        if hits.size:
            delays.append(int(hits[0]))
    false = predicted & ~np.r_[False, predicted[:-1]] & ~y
    return len(starts), delays, int(false.sum())


def interval(counts):
    # Resample whole devices. Each row is TP, FP, FN.
    rng = np.random.default_rng(9)
    ix = rng.integers(len(counts), size=(1000, len(counts)))
    tp, fp, fn = np.asarray(counts)[ix].sum(axis=1).T
    return np.quantile(
        2 * tp / np.maximum(1, 2 * tp + fp + fn), [0.025, 0.975]
    ).tolist()


def run(out=OUT):
    models, med, scaler, cuts = joblib.load(out / "bundle.joblib")
    base = simulate(seed=881, devices=24)
    report = {}
    for offset in [0, 8]:
        data = base.copy()
        data["temp_c"] += offset
        x = pd.concat([features(g) for _, g in data.groupby("device")])
        y = data.anomaly.to_numpy()
        scenario = {}
        for key, s in scores(
            models, scaler.transform(x.fillna(med)), x.to_numpy()
        ).items():
            pred = s >= cuts[key]
            m = evaluate(y, s, cuts[key])
            counts, delays = [], []
            events = false = 0
            for idx in data.groupby("device").indices.values():
                a, b = y[idx].astype(bool), pred[idx]
                counts.append([(a & b).sum(), (~a & b).sum(), (a & ~b).sum()])
                n, hits, errors = incident_metrics(a, b)
                events += n
                delays.extend(hits)
                false += errors
            m.update(
                f1_device_ci95=interval(counts),
                detected=len(delays),
                events=events,
                median_delay_s=float(np.median(delays)) if delays else None,
                false_starts_per_hour=false * 3600 / len(y),
            )
            scenario[key] = m
        report[f"offset_{offset}C"] = scenario
    (out / "stress.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    run()
