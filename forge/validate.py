"""Validation of structured findings input."""

from __future__ import annotations

from . import SEVERITIES, STATUSES
from .schema import Finding, ReportDocument

REQUIRED_FIELDS = (
    "id",
    "title",
    "severity",
    "affected_assets",
    "evidence_refs",
    "impact",
    "remediation",
    "status",
)


class ValidationError(Exception):
    """Raised when input does not match the documented findings schema."""


def _string(container, key, where, default=None):
    if key not in container:
        if default is not None:
            return default
        raise ValidationError(where + "." + key + " is required")
    value = container[key]
    if not isinstance(value, str) or not value.strip():
        raise ValidationError(where + "." + key + " must be a non-empty string")
    return value.strip()


def _string_list(container, key, where):
    if key not in container:
        raise ValidationError(where + "." + key + " is required")
    value = container[key]
    if not isinstance(value, list):
        raise ValidationError(where + "." + key + " must be a list of strings")
    result = []
    for index, item in enumerate(value):
        if not isinstance(item, str) or not item.strip():
            raise ValidationError(
                where + "." + key + "[" + str(index) + "] must be a non-empty string"
            )
        result.append(item.strip())
    return result


def validate_document(raw, source_name="findings.json"):
    """Return a ReportDocument or raise ValidationError with a field path."""
    if not isinstance(raw, dict):
        raise ValidationError("document must be a JSON object")

    findings_input = raw.get("findings")
    if not isinstance(findings_input, list):
        raise ValidationError("findings must be a list")

    title = _string(raw, "title", "document", "Engagement Report")
    scope = _string(
        raw,
        "scope",
        "document",
        "Scope was not supplied in the findings file.",
    )
    methodology = _string(
        raw,
        "methodology",
        "document",
        "Methodology was not supplied in the findings file.",
    )

    timeline_input = raw.get("timeline", [])
    if not isinstance(timeline_input, list):
        raise ValidationError("document.timeline must be a list")
    timeline = []
    for index, entry in enumerate(timeline_input):
        where = "document.timeline[" + str(index) + "]"
        if not isinstance(entry, dict):
            raise ValidationError(where + " must be an object")
        timeline.append(
            {
                "date": _string(entry, "date", where),
                "event": _string(entry, "event", where),
            }
        )

    findings = []
    for index, item in enumerate(findings_input):
        where = "findings[" + str(index) + "]"
        if not isinstance(item, dict):
            raise ValidationError(where + " must be an object")
        for field_name in REQUIRED_FIELDS:
            if field_name not in item:
                raise ValidationError(where + "." + field_name + " is required")
        finding_id = _string(item, "id", where)
        severity = _string(item, "severity", where).lower()
        status = _string(item, "status", where).lower()
        if severity not in SEVERITIES:
            raise ValidationError(
                where + ".severity must be one of: " + ", ".join(SEVERITIES)
            )
        if status not in STATUSES:
            raise ValidationError(
                where + ".status must be one of: " + ", ".join(STATUSES)
            )
        findings.append(
            Finding(
                id=finding_id,
                title=_string(item, "title", where),
                severity=severity,
                affected_assets=_string_list(item, "affected_assets", where),
                evidence_refs=_string_list(item, "evidence_refs", where),
                impact=_string(item, "impact", where),
                remediation=_string(item, "remediation", where),
                status=status,
            )
        )

    return ReportDocument(
        title=title,
        scope=scope,
        methodology=methodology,
        timeline=timeline,
        findings=findings,
        source_name=source_name,
    )
