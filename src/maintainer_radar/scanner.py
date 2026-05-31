from __future__ import annotations

import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Finding:
    severity: str
    check: str
    message: str
    recommendation: str


@dataclass(frozen=True)
class RepoReport:
    path: str
    score: int
    summary: str
    metrics: dict[str, Any]
    findings: list[Finding]

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "score": self.score,
            "summary": self.summary,
            "metrics": self.metrics,
            "findings": [asdict(finding) for finding in self.findings],
        }


IMPORTANT_FILES = {
    "readme": ["README.md", "README.rst", "README.txt"],
    "license": ["LICENSE", "LICENSE.md", "COPYING"],
    "contributing": ["CONTRIBUTING.md", ".github/CONTRIBUTING.md"],
    "security": ["SECURITY.md", ".github/SECURITY.md"],
    "code_of_conduct": ["CODE_OF_CONDUCT.md", ".github/CODE_OF_CONDUCT.md"],
}

MANIFESTS = [
    "pyproject.toml",
    "package.json",
    "Cargo.toml",
    "go.mod",
    "Gemfile",
    "composer.json",
    "pom.xml",
]


def scan_repo(path: str | Path = ".") -> RepoReport:
    root = Path(path).expanduser().resolve()
    findings: list[Finding] = []

    metrics: dict[str, Any] = {
        "has_readme": _has_any(root, IMPORTANT_FILES["readme"]),
        "has_license": _has_any(root, IMPORTANT_FILES["license"]),
        "has_contributing": _has_any(root, IMPORTANT_FILES["contributing"]),
        "has_security_policy": _has_any(root, IMPORTANT_FILES["security"]),
        "has_code_of_conduct": _has_any(root, IMPORTANT_FILES["code_of_conduct"]),
        "has_ci": any((root / ".github" / "workflows").glob("*.yml"))
        or any((root / ".github" / "workflows").glob("*.yaml")),
        "has_tests": (root / "tests").exists() or (root / "test").exists(),
        "manifests": [name for name in MANIFESTS if (root / name).exists()],
    }
    metrics.update(_git_metrics(root))

    _check_readme(root, findings, metrics)
    _required_file(findings, metrics, "has_license", "license", "Add an OSI-approved license so users can adopt the project confidently.")
    _required_file(findings, metrics, "has_contributing", "contributing", "Add CONTRIBUTING.md with setup, test, and pull request expectations.")
    _required_file(findings, metrics, "has_security_policy", "security", "Add SECURITY.md with a private vulnerability reporting path.")
    _required_file(findings, metrics, "has_code_of_conduct", "code of conduct", "Add CODE_OF_CONDUCT.md so community standards are explicit.")
    _required_file(findings, metrics, "has_ci", "continuous integration", "Add a CI workflow that runs tests on pull requests.")
    _required_file(findings, metrics, "has_tests", "tests", "Add a focused test suite for core behavior.")

    if not metrics["manifests"]:
        findings.append(
            Finding(
                "warning",
                "package manifest",
                "No recognized package manifest was found.",
                "Add the native manifest for the ecosystem, such as pyproject.toml, package.json, go.mod, or Cargo.toml.",
            )
        )

    if metrics.get("is_git_repo"):
        if metrics.get("commits_last_90_days", 0) == 0:
            findings.append(
                Finding(
                    "warning",
                    "recent maintenance",
                    "No commits were found in the last 90 days.",
                    "Make maintenance activity visible through recent commits, releases, issue triage, or documentation updates.",
                )
            )
        if metrics.get("tag_count", 0) == 0:
            findings.append(
                Finding(
                    "info",
                    "release tags",
                    "No git tags were found.",
                    "Tag releases so downstream users can pin known-good versions.",
                )
            )
    else:
        findings.append(
            Finding(
                "info",
                "git history",
                "This path is not a git repository.",
                "Run the scan from a git checkout to include activity, contributor, and release metrics.",
            )
        )

    score = _score(findings)
    summary = _summary(score, findings)
    return RepoReport(str(root), score, summary, metrics, findings)


def _check_readme(root: Path, findings: list[Finding], metrics: dict[str, Any]) -> None:
    readme = _first_existing(root, IMPORTANT_FILES["readme"])
    if readme is None:
        findings.append(
            Finding(
                "critical",
                "readme",
                "No README was found.",
                "Add a README with the problem, installation, usage, examples, and maintenance status.",
            )
        )
        return

    content = readme.read_text(encoding="utf-8", errors="ignore").strip()
    metrics["readme_chars"] = len(content)
    if len(content) < 600:
        findings.append(
            Finding(
                "warning",
                "readme depth",
                "The README is short and may not explain adoption or contribution clearly.",
                "Expand the README with a quickstart, examples, project scope, and contribution path.",
            )
        )


def _required_file(
    findings: list[Finding],
    metrics: dict[str, Any],
    key: str,
    label: str,
    recommendation: str,
) -> None:
    if metrics[key]:
        return
    findings.append(
        Finding(
            "warning",
            label,
            f"Missing {label}.",
            recommendation,
        )
    )


def _git_metrics(root: Path) -> dict[str, Any]:
    if not (root / ".git").exists():
        return {"is_git_repo": False}

    commit_count = _git_count(root, ["rev-list", "--count", "HEAD"])
    recent_commits = _git_lines(root, ["log", "--since=90 days ago", "--format=%H"])
    contributors = _git_lines(root, ["shortlog", "-sne", "HEAD"])
    tags = _git_lines(root, ["tag", "--list"])
    remote = _git_text(root, ["config", "--get", "remote.origin.url"])

    return {
        "is_git_repo": True,
        "commits_total": commit_count,
        "commits_last_90_days": len(recent_commits),
        "contributors": len(contributors),
        "tag_count": len(tags),
        "remote": remote or None,
    }


def _git_count(root: Path, args: list[str]) -> int:
    text = _git_text(root, args)
    if text is None:
        return 0
    try:
        return int(text)
    except ValueError:
        return 0


def _git_lines(root: Path, args: list[str]) -> list[str]:
    text = _git_text(root, args)
    return [] if text is None else [line for line in text.splitlines() if line.strip()]


def _git_text(root: Path, args: list[str]) -> str | None:
    try:
        result = subprocess.run(
            ["git", *args],
            cwd=root,
            check=False,
            capture_output=True,
            text=True,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip()


def _has_any(root: Path, names: list[str]) -> bool:
    return _first_existing(root, names) is not None


def _first_existing(root: Path, names: list[str]) -> Path | None:
    for name in names:
        candidate = root / name
        if candidate.exists():
            return candidate
    return None


def _score(findings: list[Finding]) -> int:
    penalty = 0
    for finding in findings:
        if finding.severity == "critical":
            penalty += 25
        elif finding.severity == "warning":
            penalty += 10
        else:
            penalty += 3
    return max(0, 100 - penalty)


def _summary(score: int, findings: list[Finding]) -> str:
    critical = sum(1 for finding in findings if finding.severity == "critical")
    warnings = sum(1 for finding in findings if finding.severity == "warning")
    if score >= 90:
        return "Strong maintenance posture with only minor follow-up items."
    if score >= 70:
        return f"Healthy project baseline with {warnings} warning(s) to address."
    if critical:
        return f"Important project basics are missing; resolve {critical} critical item(s) first."
    return f"Maintenance posture needs work; resolve {warnings} warning(s) first."

