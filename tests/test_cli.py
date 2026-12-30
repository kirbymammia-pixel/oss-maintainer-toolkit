import io
import json
import unittest
from unittest.mock import patch

from oss_maintainer_toolkit import cli


class InspectRepositoryTests(unittest.TestCase):
    def test_report_contains_metadata_and_prompts_for_missing_basics(self):
        metadata = {
            "full_name": "sample/project",
            "html_url": "https://github.com/sample/project",
            "description": "",
            "default_branch": "main",
            "stargazers_count": 4,
            "forks_count": 2,
            "open_issues_count": 3,
            "license": None,
            "archived": False,
            "pushed_at": "2025-01-02T03:04:05Z",
        }
        with patch.object(cli, "_get_json", side_effect=[metadata, {"name": "README.md"}]):
            report = cli.inspect_repository("sample/project")

        self.assertEqual(report["repository"], "sample/project")
        self.assertTrue(report["has_readme"])
        self.assertEqual(report["stars"], 4)
        self.assertEqual(len(report["prompts"]), 2)

    def test_missing_readme_is_a_prompt_not_a_fatal_error(self):
        metadata = {"license": {"spdx_id": "MIT"}, "description": "A project"}
        with patch.object(
            cli,
            "_get_json",
            side_effect=[metadata, cli.GitHubNotFoundError("GitHub API returned HTTP 404.")],
        ):
            report = cli.inspect_repository("sample/project")

        self.assertFalse(report["has_readme"])
        self.assertTrue(any("README" in prompt for prompt in report["prompts"]))

    def test_unexpected_readme_api_error_is_not_hidden(self):
        with patch.object(
            cli,
            "_get_json",
            side_effect=[{}, cli.GitHubAPIError("GitHub API returned HTTP 500.")],
        ):
            with self.assertRaisesRegex(cli.GitHubAPIError, "HTTP 500"):
                cli.inspect_repository("sample/project")

    def test_repository_format_and_timeout_are_validated(self):
        for value in ("", "sample", "sample/project/extra", "../project"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                cli.inspect_repository(value)
        with self.assertRaisesRegex(ValueError, "Timeout"):
            cli.inspect_repository("sample/project", timeout=0)


class MainTests(unittest.TestCase):
    def test_json_output(self):
        report = {"repository": "sample/project", "prompts": []}
        with patch.object(cli, "inspect_repository", return_value=report), patch(
            "builtins.print"
        ) as print_mock:
            status = cli.main(["sample/project", "--json"])

        self.assertEqual(status, 0)
        self.assertEqual(json.loads(print_mock.call_args.args[0]), report)

    def test_api_error_returns_nonzero_and_reports_error(self):
        with patch.object(
            cli, "inspect_repository", side_effect=cli.GitHubAPIError("offline")
        ), patch("sys.stderr", new=io.StringIO()) as stderr:
            status = cli.main(["sample/project"])

        self.assertEqual(status, 2)
        self.assertEqual(stderr.getvalue(), "oss-health: offline\n")


if __name__ == "__main__":
    unittest.main()
