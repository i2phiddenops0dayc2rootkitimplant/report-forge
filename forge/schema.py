"""Document structures for engagement reports."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Finding:
    id: str
    title: str
    severity: str
    affected_assets: list
    evidence_refs: list
    impact: str
    remediation: str
    status: str
    aliases: list = field(default_factory=list)

    def as_dict(self):
        return {
            "id": self.id,
            "title": self.title,
            "severity": self.severity,
            "affected_assets": list(self.affected_assets),
            "evidence_refs": list(self.evidence_refs),
            "impact": self.impact,
            "remediation": self.remediation,
            "status": self.status,
            "aliases": list(self.aliases),
        }


@dataclass
class ReportDocument:
    title: str
    scope: str
    methodology: str
    timeline: list
    findings: list
    duplicate_count: int = 0
    source_name: str = "findings.json"

    def as_dict(self):
        return {
            "title": self.title,
            "scope": self.scope,
            "methodology": self.methodology,
            "timeline": list(self.timeline),
            "findings": [finding.as_dict() for finding in self.findings],
            "duplicate_count": self.duplicate_count,
            "source_name": self.source_name,
        }
