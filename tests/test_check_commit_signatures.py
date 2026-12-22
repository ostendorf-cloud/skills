# SPDX-License-Identifier: Apache-2.0
"""Tests of the signature check, on recorded API responses. No test reaches the network."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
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
        self.event.write_text(json.dumps({"pull_request": {"number": 7}}), encoding="utf-8")
        self.environment = {
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_EVENT_PATH": str(self.event),
            "GITHUB_REPOSITORY": "example/repo",
            "GITHUB_TOKEN": "token",
        }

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
        status, _, _ = self.run_check(lambda url: [{"sha": "c" * 40, "commit": {}}])
        self.assertEqual(status, 1)

    def test_the_url_names_the_repository_and_the_pull_request(self) -> None:
        urls: list[str] = []

        def fetch(url: str) -> list[signatures.Commit]:
            urls.append(url)
            return []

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

    def test_no_token_skips_with_a_message(self) -> None:
        del self.environment["GITHUB_TOKEN"]
        status, out, _ = self.run_check(self.fail_on_fetch)
        self.assertEqual(status, 0)
        self.assertIn("GITHUB_TOKEN", out)

    def test_an_unreadable_event_file_skips(self) -> None:
        self.event.write_text("not json", encoding="utf-8")
        status, out, _ = self.run_check(self.fail_on_fetch)
        self.assertEqual(status, 0)
        self.assertIn("skipped", out)


if __name__ == "__main__":
    unittest.main()
