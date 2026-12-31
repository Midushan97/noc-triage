"""Validate the dataset and make a stratified, de-duplicated 70/15/15 split."""
import argparse
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

REQUIRED = ["incident_id", "description", "device_role", "customer_segment", "affected_users", "team"]


def preprocess(input_csv, out_dir, seed=42):
    df = pd.read_csv(input_csv)
    missing = set(REQUIRED) - set(df.columns)
    if missing or df[REQUIRED].isna().any().any():
        raise ValueError(f"bad dataset, missing columns or values: {missing}")
    # Identical tickets must not appear in both train and test.
    df = df.drop_duplicates(["description", "device_role", "customer_segment", "team"])
    train, rest = train_test_split(df, test_size=0.30, stratify=df["team"], random_state=seed)
    val, test = train_test_split(rest, test_size=0.50, stratify=rest["team"], random_state=seed)
    for name, part in (("train", train), ("validation", val), ("test", test)):
        d = Path(out_dir) / name
        d.mkdir(parents=True, exist_ok=True)
        part.to_csv(d / f"{name}.csv", index=False)
        print(name, len(part))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--input", default="data/incidents.csv")
    p.add_argument("--output", default="build/splits")
    a = p.parse_args()
    preprocess(a.input, a.output)
