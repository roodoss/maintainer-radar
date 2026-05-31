from __future__ import annotations

import json

from .scanner import RepoReport


def format_report(report: RepoReport, output_format: str) -> str:
    if output_format == "json":
        return json.dumps(report.to_dict(), indent=2, sort_keys=True)
    if output_format == "markdown":
        return _markdown(report)
    if output_format == "table":
        return _table(report)
    raise ValueError(f"Unsupported output format: {output_format}")


def _table(report: RepoReport) -> str:
    lines = [
        f"Maintainer Radar report for {report.path}",
        f"Score: {report.score}/100",
        f"Summary: {report.summary}",
        "",
        "Findings:",
    ]
    if not report.findings:
        lines.append("  No findings.")
    for finding in report.findings:
        lines.append(f"  [{finding.severity.upper()}] {finding.check}: {finding.message}")
        lines.append(f"    -> {finding.recommendation}")
    return "\n".join(lines)


def _markdown(report: RepoReport) -> str:
    lines = [
        "# Maintainer Radar Report",
        "",
        f"- Repository path: `{report.path}`",
        f"- Score: **{report.score}/100**",
        f"- Summary: {report.summary}",
        "",
        "## Metrics",
        "",
    ]
    for key, value in sorted(report.metrics.items()):
        lines.append(f"- `{key}`: `{value}`")

    lines.extend(["", "## Findings", ""])
    if not report.findings:
        lines.append("No findings.")
    for finding in report.findings:
        lines.extend(
            [
                f"### {finding.severity.upper()}: {finding.check}",
                "",
                finding.message,
                "",
                f"Recommendation: {finding.recommendation}",
                "",
            ]
        )
    return "\n".join(lines).rstrip()

