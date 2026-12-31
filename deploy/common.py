import json
import os
from pathlib import Path

import boto3

GROUP = "noc-triage-models"
ENDPOINT = os.environ.get("ENDPOINT_NAME", "noc-triage")
GOLDEN = Path(__file__).resolve().parents[1] / "tests" / "golden_cases.json"


def clients():
    return boto3.client("sagemaker"), boto3.client("sagemaker-runtime")


def approved_packages(sm):
    pages = sm.get_paginator("list_model_packages").paginate(
        ModelPackageGroupName=GROUP, ModelApprovalStatus="Approved", SortBy="CreationTime", SortOrder="Descending")
    return [p for page in pages for p in page["ModelPackageSummaryList"]]


def deployed_package(sm, endpoint=ENDPOINT):
    ep = sm.describe_endpoint(EndpointName=endpoint)
    cfg = sm.describe_endpoint_config(EndpointConfigName=ep["EndpointConfigName"])
    model = sm.describe_model(ModelName=cfg["ProductionVariants"][0]["ModelName"])
    container = model.get("PrimaryContainer") or model["Containers"][0]
    return ep, container["ModelPackageName"]


def golden_check(runtime, endpoint=ENDPOINT):
    cases = json.loads(GOLDEN.read_text())
    body = json.dumps({"instances": [c["input"] for c in cases]})
    response = runtime.invoke_endpoint(EndpointName=endpoint, ContentType="application/json", Body=body)
    preds = json.loads(response["Body"].read())["predictions"]
    for case, pred in zip(cases, preds):
        print(f"expected={case['expected']:14s} got={pred['team']:14s} confidence={pred['confidence']}")
    return all(c["expected"] == p["team"] for c, p in zip(cases, preds))
