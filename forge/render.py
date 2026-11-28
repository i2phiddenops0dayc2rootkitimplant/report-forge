"""Markdown and HTML rendering with an optional Markdown template."""

from __future__ import annotations

import html
import re

from . import SEVERITIES

PLACEHOLDERS = (
    "TITLE",
    "DATE",
    "SCOPE",
    "METHODOLOGY",
    "SEVERITY_TABLE",
    "TIMELINE",
    "FINDINGS",
    "APPENDIX",
    "COUNT",
)


class TemplateError(Exception):
    """Raised when a supplied template uses an unknown placeholder."""


def validate_template(text):
    for token in re.findall(r"\{\{([^{}]+)\}\}", text):
        name = token.strip()
        if name not in PLACEHOLDERS:
            raise TemplateError(
                "unknown placeholder {{" + name + "}}; allowed: " + ", ".join(PLACEHOLDERS)
            )


def _severity_counts(document):
    counts = {name: 0 for name in SEVERITIES}
    for finding in document.findings:
        counts[finding.severity] = counts.get(finding.severity, 0) + 1
    return counts


def _severity_table(document):
    counts = _severity_counts(document)
    lines = ["| Severity | Count |", "|---|---:|"]
    for name in SEVERITIES:
        lines.append("| " + name + " | " + str(counts[name]) + " |")
    return "\n".join(lines)


def _timeline(document):
    if not document.timeline:
        return "_No timeline entries supplied._"
    lines = ["| Date | Event |", "|---|---|"]
    for entry in document.timeline:
        lines.append("| " + entry["date"] + " | " + entry["event"] + " |")
    return "\n".join(lines)


def _findings(document):
    if not document.findings:
        return "No validated findings were supplied."
    blocks = []
    for finding in document.findings:
        lines = [
            "### " + finding.id + " - " + finding.title,
            "",
            "- Severity: " + finding.severity,
            "- Status: " + finding.status,
            "- Affected assets: " + ", ".join(finding.affected_assets),
            "- Evidence refs: " + ", ".join(finding.evidence_refs),
        ]
        if finding.aliases:
            lines.append("- Merged identifiers: " + ", ".join(finding.aliases))
        lines.extend(
            [
                "",
                "Impact: " + finding.impact,
                "",
                "Remediation: " + finding.remediation,
                "",
            ]
        )
        blocks.append("\n".join(lines))
    return "\n".join(blocks)


def _appendix(document):
    return "\n".join(
        [
            "- Input file: " + document.source_name,
            "- Findings in input: " + str(len(document.findings) + document.duplicate_count),
            "- Unique findings: " + str(len(document.findings)),
            "- Duplicates merged: " + str(document.duplicate_count),
            "- Validated fields: id, title, severity, affected_assets, evidence_refs, "
            "impact, remediation, status.",
            "- Asset names and evidence refs are copied from the input without lookup or network access.",
        ]
    )


def render_markdown(document, date, template=None):
    sections = {
        "TITLE": document.title,
        "DATE": date,
        "SCOPE": document.scope,
        "METHODOLOGY": document.methodology,
        "SEVERITY_TABLE": _severity_table(document),
        "TIMELINE": _timeline(document),
        "FINDINGS": _findings(document),
        "APPENDIX": _appendix(document),
        "COUNT": str(len(document.findings)),
    }
    if template is not None:
        validate_template(template)
        output = template
        for name, value in sections.items():
            output = output.replace("{{" + name + "}}", value)
        return output.rstrip() + "\n"

    lines = [
        "# " + document.title,
        "",
        "- Report date: " + date,
        "- Unique findings: " + str(len(document.findings)),
        "",
        "## Scope",
        "",
        document.scope,
        "",
        "## Methodology",
        "",
        document.methodology,
        "",
        "## Severity distribution",
        "",
        sections["SEVERITY_TABLE"],
        "",
        "## Timeline",
        "",
        sections["TIMELINE"],
        "",
        "## Findings",
        "",
        sections["FINDINGS"],
        "",
        "## Appendix",
        "",
        sections["APPENDIX"],
        "",
    ]
    return "\n".join(lines)


STYLE = """\
:root { color-scheme: light; }
body { font-family: Georgia, 'Times New Roman', serif; margin: 0 auto;
       max-width: 60rem; padding: 2rem 1.25rem 4rem; color: #1b2430;
       line-height: 1.55; background: #fbfaf7; }
h1 { font-size: 2rem; border-bottom: 2px solid #1b2430; padding-bottom: .4rem; }
h2 { margin-top: 2.2rem; font-size: 1.3rem; color: #28415f; }
h3 { margin-top: 1.6rem; font-size: 1.1rem; }
table { border-collapse: collapse; width: 100%; margin: 1rem 0; }
th, td { border: 1px solid #c9d0d8; padding: .45rem .6rem; text-align: left; }
th { background: #eef2f6; }
code { background: #eef2f6; padding: .1rem .25rem; }
.finding { border-left: 3px solid #28415f; padding-left: 1rem; margin-bottom: 1.6rem; }
.meta { color: #526274; font-size: .95rem; }
footer { margin-top: 3rem; border-top: 1px solid #c9d0d8; padding-top: 1rem;
         color: #526274; font-size: .9rem; }
"""


def _esc(value):
    return html.escape(str(value), quote=True)


def render_html(document, date):
    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        "<title>" + _esc(document.title) + "</title>",
        "<style>",
        STYLE,
        "</style>",
        "</head>",
        "<body>",
        "<h1>" + _esc(document.title) + "</h1>",
        '<p class="meta">Report date: '
        + _esc(date)
        + " | Unique findings: "
        + str(len(document.findings))
        + "</p>",
        "<h2>Scope</h2>",
        "<p>" + _esc(document.scope) + "</p>",
        "<h2>Methodology</h2>",
        "<p>" + _esc(document.methodology) + "</p>",
        "<h2>Severity distribution</h2>",
        "<table><thead><tr><th>Severity</th><th>Count</th></tr></thead><tbody>",
    ]
    for name, count in _severity_counts(document).items():
        parts.append("<tr><td>" + _esc(name) + "</td><td>" + str(count) + "</td></tr>")
    parts.append("</tbody></table>")
    parts.extend(
        [
            "<h2>Timeline</h2>",
            "<table><thead><tr><th>Date</th><th>Event</th></tr></thead><tbody>",
        ]
    )
    if document.timeline:
        for entry in document.timeline:
            parts.append(
                "<tr><td>"
                + _esc(entry["date"])
                + "</td><td>"
                + _esc(entry["event"])
                + "</td></tr>"
            )
    else:
        parts.append('<tr><td colspan="2">No timeline entries supplied.</td></tr>')
    parts.append("</tbody></table>")
    parts.append("<h2>Findings</h2>")
    if not document.findings:
        parts.append("<p>No validated findings were supplied.</p>")
    for finding in document.findings:
        parts.append('<section class="finding">')
        parts.append(
            "<h3>"
            + _esc(finding.id)
            + " - "
            + _esc(finding.title)
            + "</h3>"
        )
        parts.append(
            '<p class="meta">Severity: '
            + _esc(finding.severity)
            + " | Status: "
            + _esc(finding.status)
            + "</p>"
        )
        parts.append(
            "<p><strong>Affected assets:</strong> "
            + _esc(", ".join(finding.affected_assets))
            + "</p>"
        )
        parts.append(
            "<p><strong>Evidence refs:</strong> "
            + _esc(", ".join(finding.evidence_refs))
            + "</p>"
        )
        if finding.aliases:
            parts.append(
                "<p><strong>Merged identifiers:</strong> "
                + _esc(", ".join(finding.aliases))
                + "</p>"
            )
        parts.append("<p><strong>Impact:</strong> " + _esc(finding.impact) + "</p>")
        parts.append(
            "<p><strong>Remediation:</strong> " + _esc(finding.remediation) + "</p>"
        )
        parts.append("</section>")
    parts.extend(
        [
            "<h2>Appendix</h2>",
            "<ul>",
            "<li>Input file: " + _esc(document.source_name) + "</li>",
            "<li>Findings in input: "
            + str(len(document.findings) + document.duplicate_count)
            + "</li>",
            "<li>Unique findings: " + str(len(document.findings)) + "</li>",
            "<li>Duplicates merged: " + str(document.duplicate_count) + "</li>",
            "</ul>",
            "<footer>Asset names and evidence refs are copied from the input "
            "without lookup or network access.</footer>",
            "</body>",
            "</html>",
            "",
        ]
    )
    return "\n".join(parts)
