"""Create the Bedrock Guardrail and publish version 1. Run once; prints the values for .env."""
import boto3

bedrock = boto3.client("bedrock")
filters = [{"type": t, "inputStrength": "HIGH", "outputStrength": "HIGH"}
           for t in ("HATE", "INSULTS", "SEXUAL", "VIOLENCE", "MISCONDUCT")]
filters.append({"type": "PROMPT_ATTACK", "inputStrength": "HIGH", "outputStrength": "NONE"})
entities = ["NAME", "EMAIL", "PHONE", "ADDRESS", "IP_ADDRESS", "MAC_ADDRESS", "USERNAME"]
secrets = ["PASSWORD", "AWS_ACCESS_KEY", "AWS_SECRET_KEY", "CREDIT_DEBIT_CARD_NUMBER"]
guardrail = bedrock.create_guardrail(
    name="noc-triage-guardrail",
    description="PII masking, secret blocking and prompt attack filtering for NOC tickets",
    contentPolicyConfig={"filtersConfig": filters},
    sensitiveInformationPolicyConfig={"piiEntitiesConfig":
                                      [{"type": t, "action": "ANONYMIZE"} for t in entities]
                                      + [{"type": t, "action": "BLOCK"} for t in secrets]},
    blockedInputMessaging="Input blocked by safety policy.",
    blockedOutputsMessaging="Output blocked by safety policy.")
version = bedrock.create_guardrail_version(guardrailIdentifier=guardrail["guardrailId"])["version"]
print(f"export GUARDRAIL_ID={guardrail['guardrailId']}\nexport GUARDRAIL_VERSION={version}")
