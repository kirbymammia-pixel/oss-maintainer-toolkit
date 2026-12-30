"""Command-line interface for the OSS repository health report."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

_REPOSITORY = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
_API_ROOT = "https://api.github.com"


class GitHubAPIError(Exception):
    """An error returned while requesting GitHub's REST API."""


class GitHubNotFoundError(GitHubAPIError):
    """The requested GitHub resource does not exist or is not accessible."""


def _get_json(path: str, token: str | None, timeout: float) -> dict[str, Any]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "oss-maintainer-toolkit",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{_API_ROOT}{path}", headers=headers)
    try:
        with urlopen(request, timeout=timeout) as response:
            result = json.load(response)
    except HTTPError as error:
        if error.code == 403:
            raise GitHubAPIError(
                "GitHub API returned HTTP 403; check the rate limit or token."
            ) from error
        if error.code == 404:
            raise GitHubNotFoundError("GitHub API returned HTTP 404.") from error
        raise GitHubAPIError(f"GitHub API returned HTTP {error.code}.") from error
    except (TimeoutError, URLError) as error:
        raise GitHubAPIError(f"Could not reach GitHub API: {error}") from error

    if not isinstance(result, dict):
        raise GitHubAPIError("GitHub API returned an unexpected response.")
    return result


def inspect_repository(
    repository: str, token: str | None = None, timeout: float = 10
) -> dict[str, Any]:
    """Fetch repository metadata and produce observations and action prompts."""
    if not _REPOSITORY.fullmatch(repository):
        raise ValueError("Repository must be written as OWNER/REPOSITORY.")
    if any(part in {".", ".."} for part in repository.split("/")):
        raise ValueError("Repository must be written as OWNER/REPOSITORY.")
    if timeout <= 0:
        raise ValueError("Timeout must be greater than zero.")

    metadata = _get_json(f"/repos/{repository}", token, timeout)
    try:
        _get_json(f"/repos/{repository}/readme", token, timeout)
        has_readme = True
    except GitHubNotFoundError:
        has_readme = False

    license_info = metadata.get("license")
    license_name = (
        license_info.get("spdx_id")
        if isinstance(license_info, dict)
        else None
    )
    prompts = []
    if not metadata.get("description"):
        prompts.append("Add a short repository description.")
    if not has_readme:
        prompts.append("Add a README explaining the project's purpose and usage.")
    if not license_name or license_name == "NOASSERTION":
        prompts.append("Choose and add a license if you want others to reuse the code.")
    if metadata.get("archived"):
        prompts.append("This repository is archived; clarify whether it is still maintained.")

    return {
        "repository": metadata.get("full_name", repository),
        "url": metadata.get("html_url", f"https://github.com/{repository}"),
        "description": metadata.get("description"),
        "default_branch": metadata.get("default_branch"),
        "stars": metadata.get("stargazers_count", 0),
        "forks": metadata.get("forks_count", 0),
        "open_issues": metadata.get("open_issues_count", 0),
        "license": license_name,
        "has_readme": has_readme,
        "archived": bool(metadata.get("archived", False)),
        "last_pushed": metadata.get("pushed_at"),
        "prompts": prompts,
    }


def _format_timestamp(timestamp: str | None) -> str:
    if not timestamp:
        return "unknown"
    try:
        parsed = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError:
        return timestamp
    return parsed.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def _print_report(report: dict[str, Any]) -> None:
    print(f"{report['repository']} — {report['url']}")
    print(f"Description: {report['description'] or 'not set'}")
    print(f"Default branch: {report['default_branch'] or 'unknown'}")
    print(f"Stars: {report['stars']} | Forks: {report['forks']} | Open issues: {report['open_issues']}")
    print(f"License: {report['license'] or 'not detected'}")
    print(f"README: {'present' if report['has_readme'] else 'missing'}")
    print(f"Last pushed: {_format_timestamp(report['last_pushed'])}")
    if report["archived"]:
        print("Status: archived")
    if report["prompts"]:
        print("\nMaintenance prompts:")
        for prompt in report["prompts"]:
            print(f"- {prompt}")
    else:
        print("\nNo basic maintenance prompts found.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect basic metadata for a public GitHub repository."
    )
    parser.add_argument("repository", help="GitHub repository in OWNER/REPOSITORY form")
    parser.add_argument(
        "--json", action="store_true", dest="as_json", help="print the report as JSON"
    )
    parser.add_argument(
        "--timeout", type=float, default=10, help="API request timeout in seconds (default: 10)"
    )
    args = parser.parse_args(argv)

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    try:
        report = inspect_repository(args.repository, token=token, timeout=args.timeout)
    except (GitHubAPIError, ValueError) as error:
        print(f"oss-health: {error}", file=sys.stderr)
        return 2

    if args.as_json:
        print(json.dumps(report, indent=2))
    else:
        _print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
