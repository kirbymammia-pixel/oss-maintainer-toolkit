# OSS Maintainer Toolkit

`oss-health` is a small, dependency-free command-line tool that checks the
public-facing basics of a GitHub repository and returns practical maintenance
prompts. It reports metadata rather than assigning an arbitrary health score.

## Requirements

- Python 3.10 or newer
- Network access to the GitHub REST API

## Install

```sh
python -m pip install .
```

For local development, install the package in editable mode:

```sh
python -m pip install -e .
```

## Usage

```sh
oss-health OWNER/REPOSITORY
oss-health OWNER/REPOSITORY --json
```

Example:

```sh
oss-health pallets/flask
```

Unauthenticated requests use GitHub's public API rate limit. To use a higher
rate limit, set `GITHUB_TOKEN` or `GH_TOKEN` to a GitHub token with no
additional scopes required for public repositories:

```sh
GITHUB_TOKEN=ghp_yourtoken oss-health OWNER/REPOSITORY
```

The tool checks the repository metadata and whether a README exists. It reports
missing description, README, and license as prompts—not as proof that a project
is unhealthy. It does not collect contributor data or send repository contents
anywhere beyond GitHub's API.

## Development

```sh
python -m unittest discover -s tests -v
```

## Project status

This is an early, intentionally small utility. Contributions that improve
accuracy, accessibility, and documentation are welcome. See
[CONTRIBUTING.md](CONTRIBUTING.md) and [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md).

This project is independent and does not claim affiliation with GitHub or any
other service. Creating or using this tool does not guarantee eligibility for
any third-party program or benefit.
