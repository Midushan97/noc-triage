"""Roll back to the previous approved version (or --to <arn>) and reject the faulty one."""
import argparse

from common import approved_packages, clients, deployed_package
from deploy import deploy

p = argparse.ArgumentParser()
p.add_argument("--to", help="model package ARN to restore")
p.add_argument("--reason", required=True)
a = p.parse_args()
sm, _ = clients()
_, current = deployed_package(sm)
current_version = sm.describe_model_package(ModelPackageName=current)["ModelPackageVersion"]
target = a.to or next((m["ModelPackageArn"] for m in approved_packages(sm)
                       if m["ModelPackageVersion"] < current_version), None)
if not target or target == current:
    raise SystemExit("No earlier approved version to roll back to.")
print(f"rolling back {current} -> {target}")
deploy(target)  # deploys and runs the golden smoke test
sm.update_model_package(ModelPackageArn=current, ModelApprovalStatus="Rejected",
                        ApprovalDescription=f"Rolled back: {a.reason}")
_, live = deployed_package(sm)
assert live == target, f"verification failed, live package is {live}"
print(f"VERIFIED live package: {live}")
