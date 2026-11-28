#!/usr/bin/env python3
"""Build Markdown and HTML engagement reports from structured JSON findings."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone

from forge import VERSION
from forge.dedupe import deduplicate
from forge.paths import PathError, resolve_output_dir
from forge.render import TemplateError, render_html, render_markdown
from forge.validate import ValidationError, validate_document


def build_parser():
    parser = argparse.ArgumentParser(
        prog="forge.py",
        description=(
            "Validate, deduplicate, and render structured findings into a "
            "Markdown report and a self-contained HTML report."
        ),
        epilog="Exit codes: 0 success, 1 failure, 2 usage or configuration error.",
    )
    parser.add_argument(
        "--input",
        required=True,
        metavar="FILE",
        help="JSON file containing findings and optional scope, methodology, and timeline",
    )
    parser.add_argument(
        "--out-dir",
        default=".",
        metavar="DIR",
        help="destination directory for the two report files (default: current directory)",
    )
    parser.add_argument(
        "--base-name",
        default="report",
        metavar="NAME",
        help="base file name for the reports; produces NAME.md and NAME.html (default: report)",
    )
    parser.add_argument(
        "--template",
        metavar="FILE",
        help="Markdown template with double-brace placeholders documented in README.md",
    )
    parser.add_argument("--version", action="version", version="%(prog)s " + VERSION)
    return parser


def _write(path, text):
    if os.path.islink(path) or os.path.exists(path):
        raise PathError("refusing to overwrite an existing path: " + path)
    with open(path, "x", encoding="utf-8") as handle:
        handle.write(text)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    if os.path.basename(args.base_name) != args.base_name or args.base_name in ("", ".", ".."):
        print("forge.py: --base-name must be a plain file name", file=sys.stderr)
        return 2

    try:
        with open(args.input, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except json.JSONDecodeError as exc:
        print("forge.py: invalid JSON in " + args.input + ": " + str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("forge.py: cannot read input: " + str(exc), file=sys.stderr)
        return 1

    template = None
    if args.template:
        try:
            with open(args.template, "r", encoding="utf-8") as handle:
                template = handle.read()
        except OSError as exc:
            print("forge.py: cannot read template: " + str(exc), file=sys.stderr)
            return 1

    try:
        document = deduplicate(
            validate_document(raw, source_name=os.path.basename(args.input))
        )
        date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        markdown = render_markdown(document, date, template=template)
        html_text = render_html(document, date)
        out_dir = resolve_output_dir(args.out_dir)
        md_path = os.path.join(out_dir, args.base_name + ".md")
        html_path = os.path.join(out_dir, args.base_name + ".html")
        _write(md_path, markdown)
        _write(html_path, html_text)
    except ValidationError as exc:
        print("forge.py: validation failed: " + str(exc), file=sys.stderr)
        return 2
    except TemplateError as exc:
        print("forge.py: template error: " + str(exc), file=sys.stderr)
        return 2
    except PathError as exc:
        print("forge.py: " + str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("forge.py: " + str(exc), file=sys.stderr)
        return 1

    print("wrote " + md_path)
    print("wrote " + html_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
