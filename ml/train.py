"""Train the resolver-team classifier. Runs locally and as a SageMaker scikit-learn training job."""
import argparse
import os
import shutil
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, FunctionTransformer
import numpy as np

FEATURES = ["description", "device_role", "customer_segment", "affected_users"]


def build_model(c=2.0):
    prep = ColumnTransformer([
        ("text", TfidfVectorizer(ngram_range=(1, 2), min_df=2), "description"),
        ("cat", OneHotEncoder(handle_unknown="ignore"), ["device_role", "customer_segment"]),
        ("num", FunctionTransformer(np.log10), ["affected_users"]),
    ])
    return Pipeline([("prep", prep), ("clf", LogisticRegression(C=c, max_iter=2000))])


def train(train_csv, model_dir, c=2.0):
    df = pd.read_csv(train_csv)
    model = build_model(c).fit(df[FEATURES], df["team"])
    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_dir / "model.joblib")
    # Ship the serving code inside model.tar.gz so a registry entry is self-contained.
    (model_dir / "code").mkdir(exist_ok=True)
    shutil.copy(Path(__file__).with_name("inference.py"), model_dir / "code" / "inference.py")
    return model


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--c", type=float, default=2.0)
    p.add_argument("--train", default=os.environ.get("SM_CHANNEL_TRAIN", "build/splits"))
    p.add_argument("--model-dir", default=os.environ.get("SM_MODEL_DIR", "build/model"))
    a = p.parse_args()
    train(Path(a.train) / "train.csv", a.model_dir, a.c)
