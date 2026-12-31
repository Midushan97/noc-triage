"""SageMaker Pipeline: preprocess -> train -> evaluate -> gate -> register (pending approval) or fail."""
import argparse
import os

from sagemaker import image_uris
from sagemaker.model import Model
from sagemaker.model_metrics import MetricsSource, ModelMetrics
from sagemaker.processing import ProcessingInput, ProcessingOutput
from sagemaker.sklearn.estimator import SKLearn
from sagemaker.sklearn.processing import SKLearnProcessor
from sagemaker.workflow.condition_step import ConditionStep
from sagemaker.workflow.conditions import ConditionEquals
from sagemaker.workflow.fail_step import FailStep
from sagemaker.workflow.functions import Join, JsonGet
from sagemaker.workflow.model_step import ModelStep
from sagemaker.workflow.pipeline import Pipeline
from sagemaker.workflow.pipeline_context import PipelineSession
from sagemaker.workflow.properties import PropertyFile
from sagemaker.workflow.steps import ProcessingStep, TrainingStep

SKLEARN = "1.2-1"
INSTANCE = "ml.m5.large"
GROUP = "noc-triage-models"
BASE = "/opt/ml/processing"


def build(role, bucket, region, git_sha):
    session = PipelineSession(default_bucket=bucket)
    processor = SKLearnProcessor(framework_version=SKLEARN, role=role, instance_type=INSTANCE,
                                 instance_count=1, sagemaker_session=session)

    def out(name):
        return ProcessingOutput(output_name=name, source=f"{BASE}/{name}")

    prep = ProcessingStep(name="Preprocess", step_args=processor.run(
        code="ml/preprocess.py",
        inputs=[ProcessingInput(source="data/incidents.csv", destination=f"{BASE}/input")],
        outputs=[out("train"), out("validation"), out("test")],
        arguments=["--input", f"{BASE}/input/incidents.csv", "--output", BASE]))

    def split(name):
        return prep.properties.ProcessingOutputConfig.Outputs[name].S3Output.S3Uri

    estimator = SKLearn(entry_point="train.py", source_dir="ml", framework_version=SKLEARN, role=role,
                        instance_type=INSTANCE, sagemaker_session=session,
                        output_path=f"s3://{bucket}/models", max_run=900)
    training = TrainingStep(name="Train", step_args=estimator.fit({"train": split("train")}))

    report = PropertyFile(name="Evaluation", output_name="evaluation", path="evaluation.json")
    evaluation = ProcessingStep(name="Evaluate", property_files=[report], step_args=processor.run(
        code="ml/evaluate.py",
        inputs=[
            ProcessingInput(source=training.properties.ModelArtifacts.S3ModelArtifacts, destination=f"{BASE}/model"),
            ProcessingInput(source=split("test"), destination=f"{BASE}/test"),
            ProcessingInput(source="config/evaluation.json", destination=f"{BASE}/config"),
            ProcessingInput(source="ml/gate.py", destination=f"{BASE}/lib"),
        ],
        outputs=[out("evaluation")],
        arguments=["--model-dir", f"{BASE}/model", "--test", f"{BASE}/test/test.csv",
                   "--config", f"{BASE}/config/evaluation.json", "--output", f"{BASE}/evaluation"]))

    model = Model(
        image_uri=image_uris.retrieve("sklearn", region, version=SKLEARN, instance_type=INSTANCE),
        model_data=training.properties.ModelArtifacts.S3ModelArtifacts, role=role, sagemaker_session=session,
        env={"SAGEMAKER_PROGRAM": "inference.py", "SAGEMAKER_SUBMIT_DIRECTORY": "/opt/ml/model/code"})
    metrics = ModelMetrics(model_statistics=MetricsSource(
        content_type="application/json",
        s3_uri=Join(on="/", values=[
            evaluation.properties.ProcessingOutputConfig.Outputs["evaluation"].S3Output.S3Uri,
            "evaluation.json"])))
    register = ModelStep(name="Register", step_args=model.register(
        content_types=["application/json"], response_types=["application/json"],
        inference_instances=[INSTANCE], model_package_group_name=GROUP,
        approval_status="PendingManualApproval", model_metrics=metrics,
        customer_metadata_properties={"git_sha": git_sha}))

    gate = ConditionStep(
        name="EvaluationGate",
        conditions=[ConditionEquals(left=JsonGet(step_name=evaluation.name, property_file=report,
                                                 json_path="gate.passed"), right=1)],
        if_steps=[register],
        else_steps=[FailStep(name="RejectModel", error_message="Model failed the release criteria")])

    return Pipeline(name="noc-triage-pipeline", steps=[prep, training, evaluation, gate], sagemaker_session=session)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--start", action="store_true")
    a = p.parse_args()
    role = os.environ["SAGEMAKER_ROLE_ARN"]
    pipeline = build(role, os.environ["ARTIFACT_BUCKET"], os.environ["AWS_REGION"],
                     os.environ.get("GITHUB_SHA", "local"))
    pipeline.upsert(role_arn=role)
    if a.start:
        execution = pipeline.start()
        print(execution.arn)
        execution.wait(delay=30, max_attempts=80)  # raises if the gate or any step fails
