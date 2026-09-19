"""Shared secret-redaction for the dashboard's read-only data collectors.

Previously duplicated independently in refresh.py, strategy_sources.py, and
catalog_sources.py -- and the three copies had already silently drifted in
coverage (refresh.py missed plain "password: xxx" text and URL-embedded
credentials; strategy_sources.py separately missed URL-embedded credentials).
Each caller keeps its own value-coercion/truncation wrapper (they differ in
truncation limit and accepted input types); only the actual sensitive-pattern
matching lives here, so the three collectors can no longer drift apart on
what counts as a secret.
"""
import re

_KEY_VALUE_PATTERN = re.compile(
    r"(?i)(bearer\s+|(?:api[-_]?key|password|secret|token)\s*[:=]\s*)[^\s,;]+"
)
_TOKEN_PATTERN = re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{10,}|sk-[A-Za-z0-9_-]{12,})\b")
_URL_CREDENTIAL_PATTERN = re.compile(r"(https?://)[^/@\s]+:[^/@\s]+@")


def redact_secrets(text: str) -> str:
    """Substitute likely credentials in free text, preserving surrounding context."""
    text = _KEY_VALUE_PATTERN.sub(r"\1[REDACTED]", text)
    text = _TOKEN_PATTERN.sub("[REDACTED]", text)
    text = _URL_CREDENTIAL_PATTERN.sub(r"\1[REDACTED]@", text)
    return text
