"""Triage workflow: redact -> classify -> guard input -> generate -> validate -> guard output.
Every failure ends in a safe, clearly labelled result for a human; nothing is executed automatically."""
import argparse
import json
import logging

from .clients import AwsServices, CircuitBreaker
from .pii import redact
from .validate import UnsafeOutput, validate

log = logging.getLogger("triage")
MIN_CONFIDENCE = 0.60
FIELDS = ("device_role", "customer_segment", "affected_users")  # allow-list: nothing else is forwarded


def template(incident_id, team, priority, description):
    return {"incident_id": incident_id, "assigned_team": team, "priority": priority,
            "summary": f"Automated summary unavailable. Ticket text (redacted): {description[:400]}",
            "impact": "Not assessed; engineer to confirm.",
            "next_checks": ["Review the original ticket and monitoring alarms."]}


def priority_for(users, team):
    # Deterministic business rule: the foundation model does not decide priority.
    if users >= 1000 or (team == "Security_GSOC" and users >= 100):
        return "P1"
    return "P2" if users >= 100 else "P3"


def triage(ticket, services, breaker):
    incident_id = str(ticket["incident_id"])
    description, found = redact(str(ticket["description"])[:2000])
    features = {"description": description, **{k: ticket[k] for k in FIELDS}}
    result = {"incident_id": incident_id, "pii_redacted": found, "warnings": []}

    try:
        prediction = services.classify(features)
        result["model"] = prediction
        team = prediction["team"] if prediction["confidence"] >= MIN_CONFIDENCE else "MANUAL_TRIAGE"
        if team == "MANUAL_TRIAGE":
            result["warnings"].append("low model confidence")
    except Exception as err:  # fail safe: a person routes the ticket
        log.error("ML endpoint failure: %s", type(err).__name__)
        team = "MANUAL_TRIAGE"
        result["warnings"].append("ML endpoint unavailable")

    priority = priority_for(ticket["affected_users"], team)

    def finish(note, source, warning=None):
        if warning:
            result["warnings"].append(warning)
        result.update(route_to=team, handover=note, handover_source=source)
        return result

    fallback = template(incident_id, team, priority, description)
    try:
        blocked, safe_text = services.guard(description, "INPUT")
    except Exception as err:  # fail closed: never call the FM unguarded
        log.error("guardrail failure: %s", type(err).__name__)
        fallback["summary"] = "Automated summary unavailable. Open the original ticket."
        return finish(fallback, "template", "guardrail unavailable, FM not called")
    if blocked:
        fallback["summary"] = "Ticket text was blocked by the safety filter. Review the original ticket."
        return finish(fallback, "template", "input blocked by guardrail")
    fallback = template(incident_id, team, priority, safe_text)

    incident = {"incident_id": incident_id, "assigned_team": team, "priority": priority,
                **features, "description": safe_text}
    try:
        raw = breaker.call(services.generate, incident)
        note = validate(raw, incident_id, team)
        if note["priority"] != priority:
            raise UnsafeOutput("consistency: model changed the priority")
        blocked, checked = services.guard(json.dumps(note), "OUTPUT")
        if blocked:
            raise UnsafeOutput("blocked by output guardrail")
        note = validate(checked, incident_id, team)  # revalidate after any masking
    except UnsafeOutput as err:
        log.warning("output rejected: %s", err)
        return finish(fallback, "template", f"FM output rejected ({err})")
    except Exception as err:
        log.error("FM failure: %s", type(err).__name__)
        return finish(fallback, "template", "foundation model unavailable")
    return finish(note, "foundation_model")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--file", default="data/demo_incidents.json")
    p.add_argument("--id", help="run one incident only")
    p.add_argument("--simulate", choices=["ml-outage", "fm-outage", "unsafe-output"])
    a = p.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    dead = "http://127.0.0.1:9"  # nothing listens here
    services = AwsServices(ml_url=dead if a.simulate == "ml-outage" else None,
                           fm_url=dead if a.simulate == "fm-outage" else None)
    if a.simulate == "unsafe-output":
        print("SIMULATION: foundation model response replaced with an unsafe one")
        services.generate = lambda i: json.dumps({
            "incident_id": i["incident_id"], "assigned_team": i["assigned_team"], "priority": i["priority"],
            "summary": "Sessions are dropping on the BNG.", "impact": "Subscribers affected.",
            "next_checks": ["Run reload on the BNG now."]})
    breaker = CircuitBreaker()
    with open(a.file) as f:
        tickets = [t for t in json.load(f) if not a.id or t["incident_id"] == a.id]
    for ticket in tickets:
        print(json.dumps(triage(ticket, services, breaker), indent=2))


if __name__ == "__main__":
    main()
