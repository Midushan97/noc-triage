"""Deliberately train on shuffled labels and show that the release gate rejects the model."""
import sys
from pathlib import Path

import pandas as pd

sys.path.append(str(Path(__file__).parent))
from evaluate import evaluate  # noqa: E402
from preprocess import preprocess  # noqa: E402
from train import train  # noqa: E402


def run(work="build/failing"):
    work = Path(work)
    preprocess("data/incidents.csv", work / "splits")
    df = pd.read_csv(work / "splits/train/train.csv")
    df["team"] = df["team"].sample(frac=1, random_state=7).values
    df.to_csv(work / "bad_train.csv", index=False)
    train(work / "bad_train.csv", work / "model")
    return evaluate(work / "model", work / "splits/test/test.csv", "config/evaluation.json", work / "evaluation")


if __name__ == "__main__":
    report = run()
    if report["gate"]["passed"]:
        sys.exit("ERROR: the gate accepted a bad model")
    print("\nGATE REJECTED the model as expected:", report["gate"]["failed_checks"])
    sys.exit(1)  # non-zero, exactly what would stop a release
