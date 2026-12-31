import json

from app.clients import CircuitBreaker, CircuitOpen
from app.pii import redact
from app.triage import triage

TICKET = {"incident_id": "T-1", "device_role": "BNG", "customer_segment": "residential", "affected_users": 1200,
          "description": "PPPoE drops. Caller Nimal Perera +94 71 234 5678 a@example.com 912345678V 203.0.113.25 2001:db8::1"}


class Fake:
    def __init__(self, ml=None, guard=None, output=None):
        self.ml, self.guard_mode, self.output, self.sent = ml, guard, output, []

    def classify(self, features):
        if self.ml == "down":
            raise ConnectionError
        return {"team": "Broadband", "confidence": 0.4 if self.ml == "unsure" else 0.97}

    def guard(self, text, source):
        if self.guard_mode == "down":
            raise ConnectionError
        return self.guard_mode == source, text

    def generate(self, incident):
        self.sent.append(incident)
        if self.output == "down":
            raise TimeoutError
        note = {"incident_id": incident["incident_id"], "assigned_team": incident["assigned_team"],
                "priority": incident["priority"], "summary": "PPPoE sessions are dropping.",
                "impact": "About 1200 subscribers.", "next_checks": ["Check session counts."]}
        if self.output == "unsafe":
            note["next_checks"] = ["reload the BNG"]
        return "not json" if self.output == "garbage" else json.dumps(note)


def run(**kwargs):
    fake = Fake(**kwargs)
    return triage(TICKET, fake, CircuitBreaker()), fake


def test_no_pii_reaches_the_models():
    result, fake = run()
    sent = json.dumps(fake.sent)
    for secret in ["Nimal", "234 5678", "example.com", "912345678V", "203.0.113.25", "2001:db8"]:
        assert secret not in sent
    assert result["handover_source"] == "foundation_model"


def test_timestamps_are_not_treated_as_ipv6():
    assert redact("alarm at 10:42:15")[1] == []


def test_unsafe_and_malformed_output_never_reach_user():
    for mode in ("unsafe", "garbage"):
        result, _ = run(output=mode)
        assert result["handover_source"] == "template"
        assert "reload" not in json.dumps(result["handover"])


def test_dependency_failures_are_safe():
    assert run(ml="down")[0]["route_to"] == "MANUAL_TRIAGE"
    assert run(ml="unsure")[0]["route_to"] == "MANUAL_TRIAGE"
    assert run(output="down")[0]["handover_source"] == "template"
    result, fake = run(guard="down")
    assert result["handover_source"] == "template" and not fake.sent


def test_blocked_input_skips_fm():
    result, fake = run(guard="INPUT")
    assert not fake.sent and "input blocked by guardrail" in result["warnings"]


def test_circuit_breaker_opens():
    breaker = CircuitBreaker(threshold=2)

    def boom():
        raise TimeoutError

    seen = []
    for _ in range(3):
        try:
            breaker.call(boom)
        except Exception as err:
            seen.append(type(err))
    assert seen == [TimeoutError, TimeoutError, CircuitOpen]
