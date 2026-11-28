"""Tests for the engagement report builder using local fixture data."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from forge import VERSION  # noqa: E402
from forge.dedupe import deduplicate  # noqa: E402
from forge.render import TemplateError, render_html, render_markdown  # noqa: E402
from forge.validate import ValidationError, validate_document  # noqa: E402


def fixture_raw():
    return {
        "title": "Fixture Engagement",
        "scope": "Synthetic systems only.",
        "methodology": "Local review of supplied evidence.",
        "timeline": [{"date": "2026-11-20", "event": "Kickoff and evidence handoff"}],
        "findings": [
            {
                "id": "F-001",
                "title": "Weak service configuration",
                "severity": "high",
                "affected_assets": ["host-a"],
                "evidence_refs": ["EV-1"],
                "impact": "Service exposure is wider than intended.",
                "remediation": "Apply the reviewed service baseline.",
                "status": "open",
            },
            {
                "id": "f-001",
                "title": "Weak service configuration",
                "severity": "medium",
                "affected_assets": ["host-a"],
                "evidence_refs": ["EV-2"],
                "impact": "Service exposure is wider than intended.",
                "remediation": "Apply the reviewed service baseline.",
                "status": "open",
            },
            {
                "id": "F-002",
                "title": "Stale account",
                "severity": "low",
                "affected_assets": ["host-b"],
                "evidence_refs": ["EV-3"],
                "impact": "An unused account remains enabled.",
                "remediation": "Remove the account after owner confirmation.",
                "status": "in_progress",
            },
            {
                "id": "F-003",
                "title": "Stale account",
                "severity": "low",
                "affected_assets": ["host-b"],
                "evidence_refs": ["EV-4"],
                "impact": "An unused account remains enabled.",
                "remediation": "Remove the account after owner confirmation.",
                "status": "in_progress",
            },
        ],
    }


class ValidationTests(unittest.TestCase):
    def test_missing_required_field_reports_path(self):
        raw = fixture_raw()
        del raw["findings"][0]["remediation"]
        with self.assertRaises(ValidationError) as caught:
            validate_document(raw)
        self.assertIn("findings[0].remediation", str(caught.exception))

    def test_invalid_enum_values_are_rejected(self):
        raw = fixture_raw()
        raw["findings"][0]["severity"] = "urgent"
        with self.assertRaises(ValidationError):
            validate_document(raw)
        raw = fixture_raw()
        raw["findings"][0]["status"] = "maybe"
        with self.assertRaises(ValidationError):
            validate_document(raw)

    def test_wrong_list_type_is_rejected(self):
        raw = fixture_raw()
        raw["findings"][0]["evidence_refs"] = "EV-1"
        with self.assertRaises(ValidationError) as caught:
            validate_document(raw)
        self.assertIn("evidence_refs must be a list", str(caught.exception))


class DedupeTests(unittest.TestCase):
    def test_merge_by_id_and_signature(self):
        document = deduplicate(validate_document(fixture_raw()))
        self.assertEqual(len(document.findings), 2)
        self.assertEqual(document.duplicate_count, 2)
        first = document.findings[0]
        self.assertEqual(first.id, "F-001")
        self.assertEqual(first.severity, "high")
        self.assertEqual(first.evidence_refs, ["EV-1", "EV-2"])
        self.assertEqual(first.aliases, [])
        second = document.findings[1]
        self.assertEqual(second.evidence_refs, ["EV-3", "EV-4"])
        self.assertIn("F-003", second.aliases)


class RenderTests(unittest.TestCase):
    def setUp(self):
        self.document = deduplicate(validate_document(fixture_raw()))

    def test_markdown_contains_all_required_sections(self):
        text = render_markdown(self.document, "2026-11-28")
        for section in (
            "## Scope",
            "## Methodology",
            "## Severity distribution",
            "## Timeline",
            "## Findings",
            "## Appendix",
        ):
            self.assertIn(section, text)
        self.assertIn("Fixture Engagement", text)
        self.assertIn("EV-2", text)
        self.assertIn("Duplicates merged: 2", text)

    def test_html_escapes_input_and_has_no_remote_assets(self):
        raw = fixture_raw()
        raw["title"] = "<script>alert(1)</script>"
        document = deduplicate(validate_document(raw))
        text = render_html(document, "2026-11-28")
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", text)
        self.assertNotIn("<script>alert(1)</script>", text)
        self.assertIn("<style>", text)
        self.assertNotIn("http://", text)
        self.assertNotIn("https://", text)
        self.assertIn("Severity distribution", text)

    def test_template_placeholders(self):
        template = (
            "# {{TITLE}}\n\n"
            "Date: {{DATE}}\nCount: {{COUNT}}\n\n"
            "{{SCOPE}}\n{{METHODOLOGY}}\n{{SEVERITY_TABLE}}\n"
            "{{TIMELINE}}\n{{FINDINGS}}\n{{APPENDIX}}\n"
        )
        text = render_markdown(self.document, "2026-11-28", template=template)
        self.assertTrue(text.startswith("# Fixture Engagement"))
        self.assertIn("Count: 2", text)
        self.assertIn("EV-4", text)
        with self.assertRaises(TemplateError) as caught:
            render_markdown(self.document, "2026-11-28", template="{{UNKNOWN}}")
        self.assertIn("unknown placeholder", str(caught.exception))


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="forge-cli-")
        self.input_path = os.path.join(self.tmp.name, "findings.json")
        with open(self.input_path, "w", encoding="utf-8") as handle:
            json.dump(fixture_raw(), handle)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, args):
        return subprocess.run(
            [sys.executable, os.path.join(REPO, "forge.py")] + args,
            cwd=REPO,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_help_and_version(self):
        help_result = self.run_cli(["--help"])
        self.assertEqual(help_result.returncode, 0)
        for flag in ("--input", "--out-dir", "--template", "--version"):
            self.assertIn(flag, help_result.stdout)
        version_result = self.run_cli(["--version"])
        self.assertEqual(version_result.returncode, 0)
        self.assertIn(VERSION, version_result.stdout)

    def test_functional_invocation(self):
        out = os.path.join(self.tmp.name, "reports")
        os.makedirs(out, exist_ok=True)
        result = self.run_cli(["--input", self.input_path, "--out-dir", out])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("wrote " + os.path.join(out, "report.md"), result.stdout)
        self.assertIn("wrote " + os.path.join(out, "report.html"), result.stdout)
        with open(os.path.join(out, "report.md"), encoding="utf-8") as handle:
            markdown = handle.read()
        self.assertIn("## Findings", markdown)
        self.assertIn("EV-2", markdown)
        with open(os.path.join(out, "report.html"), encoding="utf-8") as handle:
            page = handle.read()
        self.assertIn("<style>", page)
        self.assertIn("Fixture Engagement", page)

    def test_template_invocation(self):
        out = os.path.join(self.tmp.name, "templated")
        os.makedirs(out, exist_ok=True)
        template_path = os.path.join(self.tmp.name, "custom.md")
        with open(template_path, "w", encoding="utf-8") as handle:
            handle.write("# {{TITLE}}\nCount {{COUNT}}\n{{FINDINGS}}\n")
        result = self.run_cli(
            [
                "--input",
                self.input_path,
                "--out-dir",
                out,
                "--template",
                template_path,
                "--base-name",
                "custom",
            ]
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(os.path.join(out, "custom.md"), encoding="utf-8") as handle:
            text = handle.read()
        self.assertTrue(text.startswith("# Fixture Engagement"))
        self.assertIn("Count 2", text)

    def test_invalid_input_and_protected_output_exit_two(self):
        broken = os.path.join(self.tmp.name, "broken.json")
        with open(broken, "w", encoding="utf-8") as handle:
            handle.write('{"findings": [{"id": "X"}]}')
        result = self.run_cli(["--input", broken, "--out-dir", self.tmp.name])
        self.assertEqual(result.returncode, 2)
        self.assertIn("validation failed", result.stderr)
        protected = self.run_cli(
            ["--input", self.input_path, "--out-dir", "/etc", "--base-name", "nope"]
        )
        self.assertEqual(protected.returncode, 2)
        self.assertIn("protected system path", protected.stderr)


if __name__ == "__main__":
    unittest.main()
