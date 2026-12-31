import json

import pytest
from evaluate import evaluate
from failing_model_demo import run as run_failing
from inference import input_fn, model_fn, predict_fn
from preprocess import preprocess
from train import train


@pytest.fixture(scope="module")
def trained(tmp_path_factory):
    work = tmp_path_factory.mktemp("ml")
    preprocess("data/incidents.csv", work / "splits")
    train(work / "splits/train/train.csv", work / "model")
    return work


def test_good_model_passes_gate(trained):
    report = evaluate(trained / "model", trained / "splits/test/test.csv", "config/evaluation.json", trained / "eval")
    assert report["gate"]["passed"] == 1, report


def test_bad_model_is_rejected(tmp_path):
    report = run_failing(tmp_path)
    assert report["gate"]["passed"] == 0
    assert "macro_f1" in report["gate"]["failed_checks"]


def test_serving_contract_on_golden_cases(trained):
    cases = json.load(open("tests/golden_cases.json"))
    data = input_fn(json.dumps({"instances": [c["input"] for c in cases]}), "application/json")
    preds = predict_fn(data, model_fn(trained / "model"))
    assert [p["team"] for p in preds] == [c["expected"] for c in cases]


def test_serving_rejects_bad_input():
    with pytest.raises(ValueError):
        input_fn(json.dumps({"instances": [{"description": "x"}]}), "application/json")
