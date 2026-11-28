# Example Engagement Report

- Report date: 2026-11-28
- Unique findings: 3

## Scope

Configuration review of the reserved addresses 192.0.2.10 and 192.0.2.20 and the reserved name example.net, as recorded in this input file.

## Methodology

Local review of supplied configuration extracts and evidence identifiers. Findings were validated, deduplicated, and arranged by severity. This tool performs no network access and does not open evidence files.

## Severity distribution

| Severity | Count |
|---|---:|
| critical | 0 |
| high | 1 |
| medium | 1 |
| low | 1 |
| informational | 0 |

## Timeline

| Date | Event |
|---|---|
| 2026-11-24 | Scope agreed and evidence bundle received |
| 2026-11-26 | Configuration review completed |
| 2026-11-28 | Findings consolidated into this report |

## Findings

### RF-001 - Remote administration exposed on a management interface

- Severity: high
- Status: open
- Affected assets: 192.0.2.10, admin.example.net
- Evidence refs: EV-101, EV-102

Impact: An administration service is reachable from a wider network segment than the access policy allows.

Remediation: Restrict the management interface to the approved network segment and confirm the rule with a policy review.

### RF-002 - Audit logging omits authentication events

- Severity: medium
- Status: in_progress
- Affected assets: 192.0.2.20
- Evidence refs: EV-203

Impact: Successful and failed logins cannot be reconstructed from the local audit trail.

Remediation: Enable the documented authentication audit rules and verify that events reach the central collector.

### RF-003 - Stale service account remains enabled

- Severity: low
- Status: mitigated
- Affected assets: example.net
- Evidence refs: EV-301

Impact: An account without a current owner remains available for interactive use.

Remediation: Confirm ownership and disable the account if no active dependency exists.


## Appendix

- Input file: findings.json
- Findings in input: 3
- Unique findings: 3
- Duplicates merged: 0
- Validated fields: id, title, severity, affected_assets, evidence_refs, impact, remediation, status.
- Asset names and evidence refs are copied from the input without lookup or network access.
