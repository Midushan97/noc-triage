"""SageMaker scikit-learn serving handlers."""
import json
from pathlib import Path

import joblib
import pandas as pd

FEATURES = ["description", "device_role", "customer_segment", "affected_users"]


def model_fn(model_dir):
    return joblib.load(Path(model_dir) / "model.joblib")


def input_fn(body, content_type):
    if content_type != "application/json":
        raise ValueError(f"unsupported content type: {content_type}")
    rows = json.loads(body)["instances"]
    if not 1 <= len(rows) <= 50:
        raise ValueError("send between 1 and 50 instances")
    for row in rows:
        if set(FEATURES) - set(row) or not 0 < len(str(row["description"])) <= 2000 or row["affected_users"] < 1:
            raise ValueError("invalid instance")
    return pd.DataFrame(rows)[FEATURES]


def predict_fn(data, model):
    out = []
    for probs in model.predict_proba(data):
        best = int(probs.argmax())
        out.append({"team": str(model.classes_[best]), "confidence": round(float(probs[best]), 4)})
    return out


def output_fn(predictions, accept):
    return json.dumps({"predictions": predictions})
