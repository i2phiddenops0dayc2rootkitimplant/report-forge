"""Deterministic deduplication of validated findings."""

from __future__ import annotations

from . import SEVERITY_RANK
from .schema import ReportDocument


def _merge(target, source):
    for name in ("affected_assets", "evidence_refs"):
        combined = list(getattr(target, name))
        for item in getattr(source, name):
            if item not in combined:
                combined.append(item)
        setattr(target, name, combined)
    if source.id.casefold() != target.id.casefold() and source.id not in target.aliases:
        target.aliases.append(source.id)
    if SEVERITY_RANK[source.severity] < SEVERITY_RANK[target.severity]:
        target.severity = source.severity


def deduplicate(document):
    """Return a new document with merged findings and a merge count."""
    by_id = {}
    by_signature = {}
    unique = []
    merges = 0

    for finding in document.findings:
        id_key = finding.id.strip().casefold()
        signature = (
            finding.title.strip().casefold(),
            tuple(sorted(item.casefold() for item in finding.affected_assets)),
        )
        existing = by_id.get(id_key)
        if existing is None:
            existing = by_signature.get(signature)
        if existing is not None:
            _merge(existing, finding)
            merges += 1
            continue
        unique.append(finding)
        by_id[id_key] = finding
        by_signature[signature] = finding

    unique.sort(key=lambda item: (SEVERITY_RANK[item.severity], item.id.casefold()))
    return ReportDocument(
        title=document.title,
        scope=document.scope,
        methodology=document.methodology,
        timeline=list(document.timeline),
        findings=unique,
        duplicate_count=merges,
        source_name=document.source_name,
    )
