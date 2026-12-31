# Demonstration script (target 4 min 30 s, limit 5 min)

Prepare first: endpoint deployed, `.env` sourced, two terminal tabs and the console tabs open. Run `python deploy/verify.py` once to warm the endpoint. Hide the account ID and any secrets.

| Time | Show | Say |
|---|---|---|
| 0:00-0:30 | docs/ARCHITECTURE.md | "This assistant routes ISP NOC incidents with a custom model and drafts handovers with a foundation model. All data is synthetic." |
| 0:30-1:20 | Pipeline graph, evaluation.json, registry version with approval note | "The model registers only if it passes the gate, and stays pending until a person approves it." |
| 1:20-1:45 | Successful deploy-model run | "Deployment is a separate workflow with its own role and environment approval." |
| 1:45-2:25 | `python deploy/verify.py` | "This is the approved package live. Signed calls succeed; the unsigned call gets 403." |
| 2:25-3:15 | `python -m app.triage --id DEMO-001` | "Fabricated PII is redacted before any model sees it, and the FM reply is validated." |
| 3:15-3:45 | `python -m app.triage --id DEMO-003` | "This ticket contains a prompt injection." (Point to the warning that actually appears.) |
| 3:45-4:10 | `python -m app.triage --id DEMO-002 --simulate fm-outage` | "Bedrock is unreachable, so the engineer gets a template and keeps the routing." |
| 4:10-4:30 | `python ml/failing_model_demo.py` | "A model trained on shuffled labels is rejected by the same gate." |

Optional if time allows: `--simulate unsafe-output` (say clearly that the model response is injected).
