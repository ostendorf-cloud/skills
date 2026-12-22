# SPDX-License-Identifier: Apache-2.0
"""Checks that GitHub reports every commit of a pull request as verified.

Usage:
    python scripts/check_commit_signatures.py

The pull request comes from the environment GitHub Actions sets: GITHUB_EVENT_NAME,
GITHUB_EVENT_PATH, GITHUB_REPOSITORY and GITHUB_TOKEN, plus GITHUB_API_URL when set. Outside
a pull request, or without a token, the check has nothing to do: it says so and exits 0, so
`task check` needs no token locally. Exits 1 when a commit is not verified, 2 when the API
cannot be read.
"""

from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
from collections.abc import Callable, Mapping
from pathlib import Path

PAGE = 100
Commit = dict[str, object]
Fetch = Callable[[str], list[Commit]]


def commit_list(data: object) -> list[Commit]:
    """The answer of the API, when it is a list of objects."""
    if not isinstance(data, list) or not all(isinstance(entry, dict) for entry in data):
        raise ValueError("the answer is not a list of objects")
    return data


def fetch_page(url: str, token: str) -> list[Commit]:
    request = urllib.request.Request(  # noqa: S310 - api.github.com or the runner's GITHUB_API_URL
        url,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - see above
        return commit_list(json.load(response))


def list_commits(api: str, repository: str, number: int, fetch: Fetch) -> list[Commit]:
    """Returns every commit of the pull request, page by page."""
    commits: list[Commit] = []
    page = 1
    while True:
        url = f"{api}/repos/{repository}/pulls/{number}/commits?per_page={PAGE}&page={page}"
        batch = fetch(url)
        commits.extend(batch)
        if len(batch) < PAGE:
            return commits
        page += 1


def unverified(commits: list[Commit]) -> list[str]:
    """Returns one line per commit GitHub does not report as verified."""
    problems = []
    for entry in commits:
        commit = entry.get("commit")
        verification = commit.get("verification") if isinstance(commit, dict) else None
        if not isinstance(verification, dict):
            verification = {}
        if verification.get("verified") is True:
            continue
        reason = verification.get("reason", "unknown")
        problems.append(f"{str(entry.get('sha', ''))[:12]}: not verified, GitHub says {reason}")
    return problems


def pull_request_number(environment: Mapping[str, str]) -> int | None:
    path = environment.get("GITHUB_EVENT_PATH", "")
    if environment.get("GITHUB_EVENT_NAME") != "pull_request" or not path:
        return None
    try:
        with Path(path).open(encoding="utf-8") as handle:
            return int(json.load(handle)["pull_request"]["number"])
    except OSError, ValueError, KeyError, TypeError:
        return None


def run(environment: Mapping[str, str], fetch: Fetch | None = None) -> int:
    number = pull_request_number(environment)
    if number is None:
        print("check commit signatures: skipped, this is not a pull request run")
        return 0
    token = environment.get("GITHUB_TOKEN", "")
    repository = environment.get("GITHUB_REPOSITORY", "")
    if not token or not repository:
        print("check commit signatures: skipped, GITHUB_TOKEN or GITHUB_REPOSITORY is not set")
        return 0
    api = environment.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
    if fetch is None:

        def fetch(url: str) -> list[Commit]:
            return fetch_page(url, token)

    try:
        commits = list_commits(api, repository, number, fetch)
    except (urllib.error.URLError, ValueError) as error:
        print(
            f"check commit signatures: cannot read the commits: {error}",
            file=sys.stderr,
        )
        return 2
    problems = unverified(commits)
    for problem in problems:
        print(f"check commit signatures: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(run(os.environ))
