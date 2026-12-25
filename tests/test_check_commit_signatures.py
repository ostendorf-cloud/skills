# SPDX-License-Identifier: Apache-2.0
"""Tests of the signature check, on recorded API responses. No test reaches the network."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from collections.abc import Sequence
from pathlib import Path
from typing import NoReturn
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_commit_signatures as signatures  # noqa: E402 - after the path above


def entry(sha: str, verified: bool, reason: str = "valid") -> signatures.Commit:
    """The part of a pulls/{number}/commits item the check reads."""
    return {
        "sha": sha,
        "commit": {"verification": {"verified": verified, "reason": reason}},
    }


class Environment(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.event = Path(self.directory.name) / "event.json"
        self.write_event()
        self.environment = {
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_EVENT_PATH": str(self.event),
            "GITHUB_REPOSITORY": "example/repo",
            "GITHUB_TOKEN": "token",
        }

    def write_event(self, head: str = "b" * 40, commits: int = 2) -> None:
        pull_request = {"number": 7, "head": {"sha": head}, "commits": commits}
        self.event.write_text(json.dumps({"pull_request": pull_request}), encoding="utf-8")

    def run_check(self, fetch: signatures.Fetch | None = None) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            status = signatures.run(self.environment, fetch)
        return status, out.getvalue(), err.getvalue()


class Verification(Environment):
    def test_all_verified_passes(self) -> None:
        status, _, err = self.run_check(lambda url: [entry("a" * 40, True), entry("b" * 40, True)])
        self.assertEqual((status, err), (0, ""))

    def test_an_unverified_commit_fails_and_names_the_reason(self) -> None:
        commits = [entry("a" * 40, True), entry("b" * 40, False, "unsigned")]
        status, _, err = self.run_check(lambda url: commits)
        self.assertEqual(status, 1)
        self.assertIn("bbbbbbbbbbbb", err)
        self.assertIn("unsigned", err)
        self.assertNotIn("aaaaaaaaaaaa", err)

    def test_a_commit_without_verification_data_fails(self) -> None:
        self.write_event(head="c" * 40, commits=1)
        status, _, _ = self.run_check(lambda url: [{"sha": "c" * 40, "commit": {}}])
        self.assertEqual(status, 1)

    def test_the_url_names_the_repository_and_the_pull_request(self) -> None:
        urls: list[str] = []

        def fetch(url: str) -> list[signatures.Commit]:
            urls.append(url)
            return [entry("b" * 40, True)]

        self.write_event(commits=1)
        self.run_check(fetch)
        self.assertEqual(
            urls,
            ["https://api.github.com/repos/example/repo/pulls/7/commits?per_page=100&page=1"],
        )

    def test_every_page_is_read(self) -> None:
        pages = {
            1: [entry(f"{n:040d}", True) for n in range(100)],
            2: [entry("f" * 40, False, "gpgverify_error")],
        }

        def fetch(url: str) -> list[signatures.Commit]:
            return pages[int(url.rsplit("=", 1)[1])]

        self.write_event(head="f" * 40, commits=101)
        status, _, err = self.run_check(fetch)
        self.assertEqual(status, 1)
        self.assertIn("ffffffffffff", err)

    def test_an_unreadable_response_is_status_two(self) -> None:
        def fetch(url: str) -> NoReturn:
            raise ValueError("bad json")

        status, _, err = self.run_check(fetch)
        self.assertEqual(status, 2)
        self.assertIn("cannot read", err)

    def test_an_answer_that_is_not_a_list_of_objects_is_status_two(self) -> None:
        for answer in (b'{"message": "no"}', b"[1]"):
            with (
                self.subTest(answer),
                mock.patch("urllib.request.urlopen", return_value=io.BytesIO(answer)),
            ):
                status, _, err = self.run_check()
            self.assertEqual(status, 2)
            self.assertIn("not a list of objects", err)


class EventCommits(Environment):
    """The listed commits must be those of the event."""

    COMMITS = (entry("a" * 40, True), entry("b" * 40, True))

    def listing(self, commits: Sequence[signatures.Commit]) -> signatures.Fetch:
        def fetch(url: str) -> list[signatures.Commit]:
            page = int(url.rsplit("=", 1)[1])
            return list(commits[(page - 1) * 100 : page * 100])

        return fetch

    def test_the_head_and_the_count_of_the_event_pass(self) -> None:
        status, _, err = self.run_check(self.listing(self.COMMITS))
        self.assertEqual((status, err), (0, ""))

    def test_another_head_is_status_two(self) -> None:
        self.write_event(head="c" * 40)
        status, _, err = self.run_check(self.listing(self.COMMITS))
        self.assertEqual(status, 2)
        self.assertIn("cccccccccccc", err)

    def test_one_commit_more_than_listed_is_status_two(self) -> None:
        self.write_event(commits=3)
        status, _, err = self.run_check(self.listing(self.COMMITS))
        self.assertEqual(status, 2)
        self.assertIn("lists 2 commits, the event has 3", err)

    def test_more_commits_than_github_lists_is_status_two(self) -> None:
        commits = [entry(f"{n:040d}", True) for n in range(250)]
        self.write_event(head=f"{249:040d}", commits=251)
        status, _, err = self.run_check(self.listing(commits))
        self.assertEqual(status, 2)
        self.assertIn("squash commits or split the pull request", err)


class CannotCheck(Environment):
    """A pull request run that cannot check fails."""

    def fail_on_fetch(self, url: str) -> NoReturn:
        raise AssertionError("the check must not ask the API")

    def assert_status_two(self, word: str) -> None:
        status, _, err = self.run_check(self.fail_on_fetch)
        self.assertEqual(status, 2)
        self.assertIn(word, err)

    def test_no_token_is_status_two(self) -> None:
        del self.environment["GITHUB_TOKEN"]
        self.assert_status_two("GITHUB_TOKEN")

    def test_no_repository_is_status_two(self) -> None:
        del self.environment["GITHUB_REPOSITORY"]
        self.assert_status_two("GITHUB_REPOSITORY")

    def test_an_unreadable_event_is_status_two(self) -> None:
        for text in ("not json", "{}", '{"pull_request": {"number": 7}}'):
            with self.subTest(text=text):
                self.event.write_text(text, encoding="utf-8")
                self.assert_status_two("event")

    def test_no_event_path_is_status_two(self) -> None:
        del self.environment["GITHUB_EVENT_PATH"]
        self.assert_status_two("event")


class Skips(Environment):
    def fail_on_fetch(self, url: str) -> NoReturn:
        raise AssertionError("the check must not ask the API")

    def test_a_push_has_nothing_to_do(self) -> None:
        self.environment["GITHUB_EVENT_NAME"] = "push"
        status, out, _ = self.run_check(self.fail_on_fetch)
        self.assertEqual(status, 0)
        self.assertIn("skipped", out)

    def test_no_environment_skips_locally(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = signatures.run({}, self.fail_on_fetch)
        self.assertEqual(status, 0)
        self.assertIn("not a pull request run", out.getvalue())


if __name__ == "__main__":
    unittest.main()
