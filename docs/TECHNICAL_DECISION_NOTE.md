# Technical Decision Note: NOC Incident Triage Assistant

## Architecture and implementation
- **AWS, ap-southeast-1.** SageMaker Pipelines and Model Registry give gating and approval natively. A serverless endpoint avoids idle cost (trade-off: cold starts).
- **TF-IDF + logistic regression.** Small, fast, explainable and enough for five-class routing. All training data is synthetic.
- **Separation of duties.** `ml-pipeline.yml` trains and registers; `deploy-model.yml` only deploys approved packages. Each uses its own short-lived OIDC role; no access keys are stored.

## Model registration and release criteria
A candidate is registered only if, on a de-duplicated held-out test set: macro F1 >= 0.85; every team's recall >= 0.80; Security/GSOC recall >= 0.90 (a missed attack costs most); p95 model latency <= 100 ms (measured in the evaluation job); artifact <= 50 MB; at least 300 test rows. Failure ends the pipeline in a Fail step. Registration is `PendingManualApproval`; a person reviews the metrics and records a reason. Deployment then runs five golden cases and reverts if any fails.

## Foundation model safety controls
- **Data protection:** only allow-listed fields are forwarded; regex redaction runs locally before any call; the input guardrail masks remaining PII and blocks secrets.
- **Unsafe output:** prompt attack and content filters; ticket text is marked as untrusted; strict JSON schema; ticket id, team and priority must match; disruptive commands, links and PII are rejected; output guardrail. Priority is a fixed rule, not an FM decision. Output is advisory and nothing is executed.

## Failure handling

| Failure | Behaviour |
|---|---|
| ML endpoint error, or confidence < 0.60 | Route to manual triage |
| Guardrail unavailable | Fail closed: FM is not called |
| FM timeout, throttling or outage | Bounded retries, circuit breaker, template handover |
| Blocked input or invalid output | Template handover with a warning |

## Rollback and verification
Run `deploy/rollback.py --reason "..."`. It selects the previous approved version, updates the endpoint, runs the golden cases, marks the faulty version `Rejected`, and checks that the live endpoint resolves to the restored package ARN. Then run `deploy/verify.py` to confirm authenticated calls succeed and unsigned calls return 403.

## Limitations
Synthetic data makes the metrics optimistic; real use needs validation on approved historical tickets and drift monitoring. Regex cannot find every name. The global inference profile may process redacted text outside the home region. The golden set is small. The pipeline uses SageMaker SDK v2 (pinned), which is deprecated and should move to v3.
