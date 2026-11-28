"""Shared definitions for the report builder."""

VERSION = "1.0.0"

SEVERITIES = ("critical", "high", "medium", "low", "informational")
STATUSES = ("open", "in_progress", "mitigated", "closed", "accepted")

SEVERITY_RANK = {name: index for index, name in enumerate(SEVERITIES)}
