"""Deploy an APPROVED model package to a serverless endpoint, smoke test it, revert if the test fails."""
import argparse
import os
import sys
import time

from common import ENDPOINT, GROUP, approved_packages, clients, golden_check


def deploy(package_arn=None):
    sm, runtime = clients()
    if not package_arn:
        found = approved_packages(sm)
        if not found:
            sys.exit("No approved model package. Approve one first.")
        package_arn = found[0]["ModelPackageArn"]
    package = sm.describe_model_package(ModelPackageName=package_arn)
    if package["ModelApprovalStatus"] != "Approved" or package.get("ModelPackageGroupName") != GROUP:
        sys.exit(f"Refusing to deploy: {package_arn} is not an approved member of {GROUP}")

    name = f"{ENDPOINT}-v{package['ModelPackageVersion']}-{int(time.time())}"
    tags = [{"Key": "model_package_arn", "Value": package_arn}]
    sm.create_model(ModelName=name, ExecutionRoleArn=os.environ["SAGEMAKER_ROLE_ARN"],
                    PrimaryContainer={"ModelPackageName": package_arn}, Tags=tags)
    sm.create_endpoint_config(EndpointConfigName=name, Tags=tags, ProductionVariants=[{
        "VariantName": "AllTraffic", "ModelName": name,
        "ServerlessConfig": {"MemorySizeInMB": 2048, "MaxConcurrency": 2}}])
    try:
        previous = sm.describe_endpoint(EndpointName=ENDPOINT)["EndpointConfigName"]
    except sm.exceptions.ClientError as err:
        if "Could not find endpoint" not in str(err):
            raise
        previous = None

    action = sm.update_endpoint if previous else sm.create_endpoint
    action(EndpointName=ENDPOINT, EndpointConfigName=name)
    time.sleep(10)
    sm.get_waiter("endpoint_in_service").wait(EndpointName=ENDPOINT)
    if sm.describe_endpoint(EndpointName=ENDPOINT)["EndpointConfigName"] != name:
        sys.exit("Update failed; SageMaker kept the previous configuration.")

    if not golden_check(runtime):
        if previous:
            sm.update_endpoint(EndpointName=ENDPOINT, EndpointConfigName=previous)
            sys.exit(f"Smoke test failed; reverting to {previous}")
        sm.delete_endpoint(EndpointName=ENDPOINT)
        sys.exit("Smoke test failed on first deployment; endpoint deleted.")
    print(f"DEPLOYED {package_arn} to {ENDPOINT}")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--package-arn", default=None)
    deploy(p.parse_args().package_arn or None)
