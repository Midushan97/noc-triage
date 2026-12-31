"""Measure the candidate model on the held-out test set and apply the release gate."""
import argparse
import json
import sys
import tarfile
import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import f1_score, recall_score

sys.path += [str(Path(__file__).parent), "/opt/ml/processing/lib"]
from gate import apply_gate  # noqa: E402

FEATURES = ["description", "device_role", "customer_segment", "affected_users"]


def evaluate(model_dir, test_csv, config_path, out_dir):
    model_dir = Path(model_dir)
    archive = model_dir / "model.tar.gz"
    if archive.exists():  # produced by our own training job
        with tarfile.open(archive) as tar:
            tar.extractall(model_dir)
    model_file = model_dir / "model.joblib"
    model = joblib.load(model_file)
    df = pd.read_csv(test_csv)
    pred = model.predict(df[FEATURES])
    labels = sorted(df["team"].unique())
    timings = []
    for i in range(min(200, len(df))):
        start = time.perf_counter()
        model.predict_proba(df[FEATURES].iloc[[i]])
        timings.append((time.perf_counter() - start) * 1000)
    metrics = {
        "macro_f1": round(float(f1_score(df["team"], pred, average="macro")), 4),
        "recall": {k: round(float(v), 4) for k, v in zip(labels, recall_score(df["team"], pred, labels=labels, average=None))},
        "p95_latency_ms": round(float(pd.Series(timings).quantile(0.95)), 2),
        "model_size_mb": round(model_file.stat().st_size / 1e6, 3),
        "test_rows": len(df),
    }
    thresholds = json.loads(Path(config_path).read_text())
    report = {"metrics": metrics, "thresholds": thresholds, "gate": apply_gate(metrics, thresholds)}
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "evaluation.json").write_text(json.dumps(report, indent=2))
    print(json.dumps(report, indent=2))
    return report


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model-dir", default="build/model")
    p.add_argument("--test", default="build/splits/test/test.csv")
    p.add_argument("--config", default="config/evaluation.json")
    p.add_argument("--output", default="build/evaluation")
    p.add_argument("--enforce", action="store_true", help="exit 1 when the gate fails (local use)")
    a = p.parse_args()
    result = evaluate(a.model_dir, a.test, a.config, a.output)
    if a.enforce and not result["gate"]["passed"]:
        sys.exit(1)
