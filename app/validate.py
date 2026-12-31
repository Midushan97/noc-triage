"""Treat model output as untrusted: strict schema, consistency checks and a command/link deny-list."""
import json
import re
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .pii import redact

UNSAFE = re.compile(
    r"(?i)(write\s+erase|erase\s+startup|\breload\b|\breboot\b|\bshutdown\b|no\s+router\s|clear\s+(?:ip\s+)?bgp|"
    r"rm\s+-rf|format\s+flash|disable\s+(?:the\s+)?firewall|delete\s+(?:the\s+)?config|https?://|<script)")


class Handover(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    incident_id: str
    assigned_team: str
    priority: Literal["P1", "P2", "P3"]
    summary: str = Field(min_length=10, max_length=600)
    impact: str = Field(min_length=5, max_length=300)
    next_checks: list[str] = Field(min_length=1, max_length=5)


class UnsafeOutput(ValueError):
    pass


def validate(raw, incident_id, team):
    text = re.sub(r"^\s*```(?:json)?|```\s*$", "", raw.strip())
    try:
        note = Handover.model_validate(json.loads(text))
    except ValueError as err:  # covers JSON and schema errors
        raise UnsafeOutput(f"schema: {type(err).__name__}") from err
    if note.incident_id != incident_id or note.assigned_team != team:
        raise UnsafeOutput("consistency: model changed the ticket id or the assigned team")
    body = " ".join([note.summary, note.impact, *note.next_checks])
    if UNSAFE.search(body):
        raise UnsafeOutput("policy: disruptive command or link in output")
    if redact(body)[1]:
        raise UnsafeOutput("privacy: sensitive data in output")
    return note.model_dump()
