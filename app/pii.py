"""First-layer PII and secret redaction, applied locally before any data leaves the application."""
import ipaddress
import re

PATTERNS = [
    ("SECRET", re.compile(r"(?i)\b(password|passwd|secret|community|token|api[_-]?key)\b\s*(?:[:=]|is)?\s*\S+")),
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]*\w\b")),
    ("NIC", re.compile(r"\b(?:\d{9}[VvXx]|(?:19|20)\d{10})\b")),
    ("CARD", re.compile(r"\b(?:\d[ -]?){15,16}\b")),
    ("PHONE", re.compile(r"(?<![\w.])(?:\+94|0094|0)[ -]?\d{2}[ -]?\d{3}[ -]?\d{4}(?!\w)")),
    ("ACCOUNT", re.compile(r"\bACC[- ]?\d{5,}\b", re.I)),
    ("MAC", re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")),
    ("IPV4", re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?(?![\d]|\.\d)")),
    ("NAME", re.compile(r"(?<=Caller )[A-Z][a-z]+(?: [A-Z][a-z]+)+")),
]
IPV6_CANDIDATE = re.compile(r"(?<![\w:])[0-9A-Fa-f]{0,4}(?::[0-9A-Fa-f]{0,4}){2,7}(?:/\d{1,3})?(?![\w:])")


def _ipv6(match):
    try:
        ipaddress.IPv6Address(match.group(0).split("/")[0])
        return "[IPV6]"
    except ValueError:
        return match.group(0)


def redact(text):
    """Return (redacted_text, sorted list of the categories found)."""
    found = set()
    for label, pattern in PATTERNS:
        text, count = pattern.subn(f"[{label}]", text)
        if count:
            found.add(label)
    redacted = IPV6_CANDIDATE.sub(_ipv6, text)
    if redacted != text:
        found.add("IPV6")
    return redacted, sorted(found)
