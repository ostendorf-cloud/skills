# SPDX-License-Identifier: Apache-2.0
"""Tests of the commit guard: every rule with a blocked call and a similar one that passes."""

import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins/guardrails/hooks"))

import commit_guard
from guardrails_case import RepositoryCase, payload, run_hook


class CommitCase(RepositoryCase):
    def reasons(self, command: str) -> str:
        return "\n".join(commit_guard.judge(self.call(command)).reasons)

    def assert_denied(self, command: str, part: str) -> None:
        self.assertIn(part, self.reasons(command), command)

    def assert_passes(self, *commands: str) -> None:
        for command in commands:
            self.assertEqual(self.reasons(command), "", command)


class Bypass(CommitCase):
    def test_flags_that_skip_a_check(self) -> None:
        for flags in ("-n", "-nm 'fix: a'", "-an", "--no-verify", "--no-verif", "--no-gpg-sign",
                      "--no-gpg"):  # fmt: skip
            with self.subTest(flags=flags):
                self.assert_denied(f"git commit -s -S {flags}", "skips a check")

    def test_similar_flags_pass(self) -> None:
        self.assert_passes(
            "git commit -S -sm 'fix: a'",
            "git commit -S -s -m 'fix: -n is denied'",
            "git commit -S -s --no-edit --amend",
            "git commit -S -s --no-verbose -m 'fix: a'",
            "git commit -S -s -m 'fix: a' -m -n",
        )

    def test_config_that_skips_a_check(self) -> None:
        self.assert_denied("git -c core.hooksPath=/dev/null commit -sS", "core.hooksPath")
        self.assert_denied("git -c commit.gpgSign=false commit -sS", "signature")
        self.assert_passes("git -c commit.gpgsign=true commit -sS -m 'fix: a'")

    def test_every_commit_of_a_call_is_read(self) -> None:
        self.assert_denied("cd . && git commit -S -sm 'fix: a' && git -C . commit -n", "skips")
        self.assert_passes("git log -n 1 && git commit -S -sm 'fix: a'")


class Message(CommitCase):
    def test_subject(self) -> None:
        self.assert_denied("git commit -S -sm 'added a thing'", "Conventional Commit")
        self.assert_denied(f"git commit -S -sm 'fix: {'a' * 80}'", "at most 72")
        self.assert_passes("git commit -S -sm 'fix(api): a thing' -m 'why it is needed'")

    def test_attribution(self) -> None:
        trailer = "Co-Authored-By: Claude <x@example.com>"
        self.assert_denied(f"git commit -S -sm 'fix: a' -m '{trailer}'", "attribution")
        self.assert_passes("git commit -S -sm 'fix: read the Claude settings'")

    def test_message_from_a_file_and_stdin(self) -> None:
        self.file("bad", "nope\n")
        self.file("good", "fix: a\n")
        self.assert_denied("git commit -sS -F bad", "Conventional Commit")
        self.assert_passes("git commit -sS -F good", "git commit -sS --file=good")
        self.assert_denied("git commit -sS -F - <<'EOF'\nnope\nEOF", "Conventional Commit")
        self.assert_passes("git commit -sS -F - <<'EOF'\nfix: it's done\nEOF")

    def test_message_from_a_heredoc_substitution(self) -> None:
        command = "git commit -sS -m \"$(cat <<'EOF'\n{}\n\nit's (why)\nEOF\n)\""
        self.assert_denied(command.format("nope"), "Conventional Commit")
        self.assert_passes(command.format("fix: a"))

    def test_a_message_that_cannot_be_read_passes(self) -> None:
        self.assert_passes(
            "git commit -sS",
            'git commit -sS -m "$MESSAGE"',
            "git commit -sS --fixup HEAD",
            "git commit -sS -C HEAD",
            "git commit -sS --amend --no-edit",
            "git commit -sS -F missing",
        )


class Trailers(CommitCase):
    CLAUDE = "Co-Authored-By: Claude <x@example.com>"

    def test_attribution_in_a_trailer(self) -> None:
        for options in (
            f"-m 'fix: a' --trailer '{self.CLAUDE}'",
            f"-m 'fix: a' --trailer='{self.CLAUDE.replace(': ', '=')}'",
            f"--trailer '{self.CLAUDE}'",
            f"--amend --no-edit --trailer '{self.CLAUDE}'",
        ):
            with self.subTest(options=options):
                self.assert_denied(f"git commit -S -s {options}", "attribution")

    def test_other_trailers_pass(self) -> None:
        self.assert_passes(
            "git commit -S -s -m 'fix: a' --trailer 'Reviewed-by: Jane <j@example.com>'",
            "git commit -S -s --trailer 'Refs: a=b'",
        )


class UnknownDirectory(CommitCase):
    def test_the_signature_setting_of_the_call_is_read(self) -> None:
        self.git("config", "commit.gpgsign", "true")
        for command in (
            'cd "$(git rev-parse --show-toplevel)" && git commit -s -m "fix: a"',
            'git -C "$REPO" commit -s -m "fix: a"',
        ):
            self.assert_passes(command)
        self.git("config", "commit.gpgsign", "false")
        self.assert_denied('cd $REPO && git commit -s -m "fix: a"', "needs -S")


class SignOffAndSignature(CommitCase):
    def test_both_are_required(self) -> None:
        self.assert_denied("git commit -m 'fix: a'", "needs -s -S")
        self.assert_denied("git commit -s -m 'fix: a'", "needs -S")
        self.assert_denied("git commit -S -m 'fix: a'", "needs -s")
        self.assert_passes(
            "git commit --signoff --gpg-sign -m 'fix: a'",
            "git commit -S -m 'fix: a' -m 'Signed-off-by: Jane Doe <jane@example.com>'",
        )

    def test_the_configuration_signs(self) -> None:
        self.git("config", "commit.gpgsign", "yes")
        self.assert_passes("git commit -s -m 'fix: a'")

    def test_switches(self) -> None:
        os.environ["GUARDRAILS_COMMIT_SIGNOFF"] = "off"
        self.assert_denied("git commit -m 'fix: a'", "needs -S")
        os.environ["GUARDRAILS_COMMIT_SIGNATURE"] = "off"
        self.assert_passes("git commit -m 'fix: a'")


class Program(RepositoryCase):
    def test_deny(self) -> None:
        result = run_hook(
            "commit_guard.py", payload("Bash", str(self.repo), command="git commit -n")
        )
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")

    def test_broken_input(self) -> None:
        result = run_hook("commit_guard.py", "{")
        self.assertEqual(result.returncode, 1)
        self.assertIn("guardrails: commit guard failed:", result.stderr)


if __name__ == "__main__":
    unittest.main()
