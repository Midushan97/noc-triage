"""List model versions, or record a human approval decision."""
import argparse

from common import GROUP, clients

p = argparse.ArgumentParser()
p.add_argument("--arn")
p.add_argument("--status", choices=["Approved", "Rejected"], default="Approved")
p.add_argument("--reason", default="")
a = p.parse_args()
sm, _ = clients()
if a.arn:
    if not a.reason:
        p.error("--reason is required")
    sm.update_model_package(ModelPackageArn=a.arn, ModelApprovalStatus=a.status, ApprovalDescription=a.reason)
for m in sm.list_model_packages(ModelPackageGroupName=GROUP)["ModelPackageSummaryList"]:
    print(m["ModelPackageVersion"], m["ModelApprovalStatus"], m["ModelPackageArn"])
