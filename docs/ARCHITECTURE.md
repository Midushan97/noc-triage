# Architecture

```mermaid
flowchart TB
  subgraph CI["GitHub Actions (OIDC, no stored keys)"]
    W1["ml-pipeline.yml: tests, then start pipeline"]
    W2["deploy-model.yml: environment approval"]
  end
  subgraph SM["SageMaker AI"]
    P1[Preprocess] --> P2[Train] --> P3[Evaluate] --> G{Release gate}
    G -- fail --> F[Pipeline fails]
    G -- pass --> R["Model Registry: PendingManualApproval"]
    R -- human approval --> A[Approved version]
    E["Serverless endpoint (SigV4)"]
  end
  W1 --> P1
  A --> W2 --> E

  U[NOC engineer] --> APP[Triage application]
  APP --> RED[Local PII redaction]
  RED -- features --> E
  E -- team and confidence --> APP
  APP --> GI["Bedrock Guardrail: input"]
  GI --> FM[Nova 2 Lite]
  FM --> V["Schema and policy validation"]
  V --> GO["Bedrock Guardrail: output"]
  GO --> U
  E -. failure or low confidence .-> MT[Manual triage]
  FM -. failure, block or invalid .-> T[Template handover]
  MT --> U
  T --> U
```
