# NOC Incident Triage Assistant

Applied AI Deployment assessment, MSc in Data Science and AI, University of Moratuwa. Author: E.M Dewmina.

Docs: [architecture](docs/ARCHITECTURE.md) | [decision note](docs/TECHNICAL_DECISION_NOTE.md) | [proposal](docs/PROPOSAL.md) | [evidence](docs/EVIDENCE.md) | [demo script](docs/DEMO_SCRIPT.md)

## Layout
`data/` synthetic data | `ml/` training, evaluation, gate, serving | `pipelines/` SageMaker pipeline | `deploy/` approve, deploy, verify, rollback | `app/` triage workflow | `infra/` IAM, guardrail, cleanup | `tests/`

## 1. Run locally (no AWS needed)
Python 3.10 recommended.

    python -m venv .venv && source .venv/bin/activate
    pip install -r requirements-dev.txt
    pytest -q
    python ml/preprocess.py
    python ml/train.py
    python ml/evaluate.py --enforce
    python ml/failing_model_demo.py     # exits 1 on purpose: the gate rejects the model

## 2. AWS setup (once)
Needs an AWS account with admin access for setup, AWS CLI v2, a GitHub repository, and Bedrock and SageMaker available to the account. Set a billing alert first.

    export AWS_REGION=ap-southeast-1
    aws cloudformation deploy --template-file infra/bootstrap.yaml --stack-name noc-triage \
      --capabilities CAPABILITY_IAM --parameter-overrides GitHubRepo=OWNER@OWNER_ID/REPO@REPO_ID
    aws cloudformation describe-stacks --stack-name noc-triage --query "Stacks[0].Outputs"
    pip install -r requirements.txt
    python infra/create_guardrail.py
    cp .env.example .env                 # fill in, then: source .env

Repositories created, renamed or transferred after 15 July 2026 identify themselves with numeric IDs, as above. Get them from `https://api.github.com/repos/OWNER/REPO` (`owner.id` and `id`). Older repositories use plain `OWNER/REPO`.

If your account already has the GitHub OIDC provider, add `CreateOidcProvider=false`.

In GitHub, add repository **variables**: `AWS_REGION`, `ARTIFACT_BUCKET`, `SAGEMAKER_ROLE_ARN`, `PIPELINE_ROLE_ARN`, `DEPLOY_ROLE_ARN`. Create an environment named `production` with yourself as required reviewer (availability on private repositories depends on your GitHub plan).

## 3. Train, approve, deploy
1. Push to `main` (or run **ml-pipeline** manually).
2. `python deploy/approve_model.py` lists versions; then `python deploy/approve_model.py --arn ARN --reason "Gate passed, metrics reviewed"`.
3. Run the **deploy-model** workflow and approve it.
4. `python deploy/verify.py`

## 4. Use the application
Run with credentials that have the `AppPolicyArn` permissions.

    python -m app.triage --id DEMO-001
    python -m app.triage --id DEMO-003
    python -m app.triage --id DEMO-002 --simulate fm-outage
    python -m app.triage --id DEMO-002 --simulate ml-outage
    python -m app.triage --id DEMO-002 --simulate unsafe-output

## 5. Rollback
Needs two approved versions (run the pipeline and approve twice). An operator runs:

    python deploy/rollback.py --reason "misrouting observed"

Alternative: run **deploy-model** with the earlier approved package ARN.

## 6. Clean up
    python infra/cleanup.py
    aws s3 rm s3://$ARTIFACT_BUCKET --recursive
    aws cloudformation delete-stack --stack-name noc-triage

Also check CloudWatch log groups and the default SageMaker bucket.

## Reused code and own contributions
- Libraries and services: scikit-learn, pydantic, boto3, SageMaker Python SDK, pytest, GitHub Actions `checkout`, `setup-python`, `configure-aws-credentials`.
- No workshop code is included.
- The initial code, synthetic data generator and documents were produced with an AI assistant (Claude).
- My own contributions: _TODO: list what you configured, tested, changed and verified._
