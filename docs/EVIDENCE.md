# Supporting evidence (capture from your own AWS account, save in docs/evidence/)

| Rubric item | Marks | Implemented in | Evidence file to capture | Link |
|---|---|---|---|---|
| Automated cloud ML pipeline | 10 | pipelines/pipeline.py, ml-pipeline.yml | 01-pipeline-graph.png, 02-actions-run.png | |
| Registration gate and failure test | 10 | ml/gate.py, ml/failing_model_demo.py | 03-evaluation.json, 04-gate-rejected.txt | |
| Registry, versioning, approval | 10 | deploy/approve_model.py | 05-registry-two-versions.png, 06-approval-note.png | |
| Separate deployment workflow | 10 | deploy-model.yml | 07-deploy-run.png, 08-environment-approval.png | |
| Authenticated inference and verification | 7 | deploy/verify.py | 09-verify-output.txt | |
| Rollback strategy | 3 | deploy/rollback.py | Decision note (live rollback not required) | |
| FM integration | 10 | app/triage.py | 10-demo-001.txt | |
| Output validation | 8 | app/validate.py | 11-unsafe-output.txt, 12-pytest.txt | |
| PII handling | 8 | app/pii.py | 10-demo-001.txt, 12-pytest.txt | |
| Safety and guardrails | 8 | infra/create_guardrail.py | 13-guardrail.png, 14-demo-003.txt | |
| Dependency failure handling | 6 | app/triage.py, app/clients.py | 15-ml-outage.txt, 16-fm-outage.txt | |
| Demonstration video | 4 | docs/DEMO_SCRIPT.md | video link | |

Resources cleaned up after capture: 17-cleanup.txt
