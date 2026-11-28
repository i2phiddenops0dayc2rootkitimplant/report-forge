# report-forge

A report builder for structured engagement findings. It validates a JSON input, merges duplicate entries, and writes a Markdown report plus a self-contained HTML report with scope, methodology, severity distribution, timeline, findings, and appendix sections.

## Features

- Field validation with precise error paths, so a bad severity or missing impact is easy to locate.
- Deduplication by finding id and by title plus affected assets, with merged evidence refs and recorded aliases.
- Severity-ordered findings, a count table, and a timeline table.
- HTML output with a small embedded stylesheet, escaped input values, and no remote assets.
- Optional Markdown template using documented double-brace placeholders.
- Python 3 standard library only. No network calls, no telemetry, no package install.

## Install

Copy the repository onto the machine and run the entry point with Python 3.9 or newer.

```
git clone <your-fork-url> report-forge
cd report-forge
python3 forge.py --help
```

## Input schema

The input is a JSON object. `findings` is required; `title`, `scope`, `methodology`, and `timeline` are optional.

Each finding requires:

| Field | Type | Notes |
|---|---|---|
| `id` | string | Short stable identifier, for example `RF-001`. |
| `title` | string | One-line summary. |
| `severity` | string | `critical`, `high`, `medium`, `low`, or `informational`. |
| `affected_assets` | list of strings | Hosts, services, or records in scope. |
| `evidence_refs` | list of strings | Evidence identifiers, not file contents. |
| `impact` | string | What the finding enables or exposes. |
| `remediation` | string | Concrete corrective action. |
| `status` | string | `open`, `in_progress`, `mitigated`, `closed`, or `accepted`. |

Timeline entries are objects with `date` and `event` strings. See `examples/findings.json`.

## Usage

Build both reports from a findings file:

```
python3 forge.py --input examples/findings.json --out-dir ./out
```

Choose different file names:

```
python3 forge.py --input findings.json --out-dir ./out --base-name client-report
```

Use a house-style Markdown template:

```
python3 forge.py --input findings.json --out-dir ./out --template house-style.md
```

Exit codes: `0` success, `1` failure, `2` usage, validation, template, or output error.

## Template placeholders

A template is plain Markdown. Every placeholder is replaced once, using string substitution only. Unknown placeholders are rejected before any file is written.

| Placeholder | Replacement |
|---|---|
| `{{TITLE}}` | Report title from the input. |
| `{{DATE}}` | Report date in `YYYY-MM-DD` form. |
| `{{SCOPE}}` | Scope note. |
| `{{METHODOLOGY}}` | Methodology summary. |
| `{{SEVERITY_TABLE}}` | Markdown table of severity counts. |
| `{{TIMELINE}}` | Markdown timeline table, or a short note when empty. |
| `{{FINDINGS}}` | All finding sections. |
| `{{APPENDIX}}` | Input and deduplication summary. |
| `{{COUNT}}` | Number of unique findings. |

A minimal template:

```
# {{TITLE}}

Date: {{DATE}} | Findings: {{COUNT}}

{{SCOPE}}

{{METHODOLOGY}}

{{SEVERITY_TABLE}}

{{TIMELINE}}

{{FINDINGS}}

{{APPENDIX}}
```

The HTML report ignores the template and always uses the built-in layout.

## Output

`examples/report.md` and `examples/report.html` show both formats for the example findings. Evidence references stay as identifiers; the tool does not fetch, resolve, or open them.

## Tests

```
python3 -m unittest discover -s tests
```

Tests use local fixtures and cover validation failures, deduplication, both renderers, template substitution, HTML escaping, and the command line entry point.

## Limitations

- Validation checks structure and enumerations; it does not judge whether an impact statement is accurate.
- Deduplication merges by exact normalized id or by title plus affected assets. Near-duplicate wording stays separate.
- Markdown tables and headings follow one house layout unless a template is supplied; the HTML layout is fixed.
- Existing report files are never overwritten; remove or rename them before a rerun.
