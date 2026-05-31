import json
import tempfile
import unittest
from pathlib import Path

from maintainer_radar.report import format_report
from maintainer_radar.scanner import scan_repo


class ScannerTests(unittest.TestCase):
    def test_complete_repository_gets_high_score(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "README.md").write_text("# Demo\n\n" + "Useful docs. " * 80)
            (root / "LICENSE").write_text("MIT")
            (root / "CONTRIBUTING.md").write_text("Run tests before sending a PR.")
            (root / "SECURITY.md").write_text("Report vulnerabilities by email.")
            (root / "CODE_OF_CONDUCT.md").write_text("Be respectful.")
            (root / "pyproject.toml").write_text("[project]\nname='demo'\n")
            (root / "tests").mkdir()
            (root / ".github" / "workflows").mkdir(parents=True)
            (root / ".github" / "workflows" / "ci.yml").write_text("name: ci\n")

            report = scan_repo(root)

            self.assertGreaterEqual(report.score, 90)
            self.assertEqual([f.severity for f in report.findings], ["info"])

    def test_empty_repository_reports_missing_basics(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = scan_repo(tmp)

            checks = {finding.check for finding in report.findings}
            self.assertIn("readme", checks)
            self.assertIn("license", checks)
            self.assertLess(report.score, 50)

    def test_json_report_is_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = scan_repo(tmp)
            payload = json.loads(format_report(report, "json"))

            self.assertEqual(payload["score"], report.score)
            self.assertIn("findings", payload)


if __name__ == "__main__":
    unittest.main()

