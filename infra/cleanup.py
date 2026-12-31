"""Delete billable and leftover resources. Delete the CloudFormation stack afterwards."""
import os

import boto3

sm = boto3.client("sagemaker")
NAME = os.environ.get("ENDPOINT_NAME", "noc-triage")


def attempt(label, fn, **kwargs):
    try:
        fn(**kwargs)
        print("deleted", label)
    except Exception as err:
        print("skipped", label, "-", err)


attempt("endpoint", sm.delete_endpoint, EndpointName=NAME)
for c in sm.list_endpoint_configs(NameContains=f"{NAME}-v", MaxResults=100)["EndpointConfigs"]:
    attempt(c["EndpointConfigName"], sm.delete_endpoint_config, EndpointConfigName=c["EndpointConfigName"])
for m in sm.list_models(NameContains=f"{NAME}-v", MaxResults=100)["Models"]:
    attempt(m["ModelName"], sm.delete_model, ModelName=m["ModelName"])
for p in sm.list_model_packages(ModelPackageGroupName="noc-triage-models", MaxResults=100)["ModelPackageSummaryList"]:
    attempt(p["ModelPackageArn"], sm.delete_model_package, ModelPackageName=p["ModelPackageArn"])
attempt("pipeline", sm.delete_pipeline, PipelineName="noc-triage-pipeline")
if os.environ.get("GUARDRAIL_ID"):
    attempt("guardrail", boto3.client("bedrock").delete_guardrail, guardrailIdentifier=os.environ["GUARDRAIL_ID"])
print("Now empty the artifact bucket and delete the CloudFormation stack (see README).")
