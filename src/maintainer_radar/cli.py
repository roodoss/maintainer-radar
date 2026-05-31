from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .report import format_report
from .scanner import scan_repo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="maintainer-radar",
        description="Audit open-source repository maintenance health.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    subparsers = parser.add_subparsers(dest="command")

    scan = subparsers.add_parser("scan", help="Scan a repository and print a report.")
    scan.add_argument("path", nargs="?", default=".", help="Repository path to scan.")
    scan.add_argument(
        "--format",
        choices=["table", "json", "markdown"],
        default="table",
        help="Report output format.",
    )
    scan.add_argument("--output", help="Optional file path for the report.")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command in (None, "scan"):
        report = scan_repo(args.path if hasattr(args, "path") else ".")
        output_format = args.format if hasattr(args, "format") else "table"
        rendered = format_report(report, output_format)
        output = getattr(args, "output", None)
        if output:
            Path(output).write_text(rendered + "\n", encoding="utf-8")
        else:
            sys.stdout.write(rendered + "\n")
        return 1 if any(finding.severity == "critical" for finding in report.findings) else 0

    parser.print_help()
    return 2

