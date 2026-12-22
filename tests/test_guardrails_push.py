# SPDX-License-Identifier: Apache-2.0
"""Tests of the push guard: every rule with a blocked call and a similar one that passes."""

import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins/guardrails/hooks"))

import _command
import push_guard
from guardrails_case import RepositoryCase, payload, run_hook


class PushCase(RepositoryCase):
    def reasons(self, command: str) -> str:
        return "\n".join(push_guard.judge(self.call(command)).reasons)

    def assert_denied(self, command: str, part: str = "") -> None:
        reasons = self.reasons(command)
        self.assertTrue(reasons, command)
        self.assertIn(part, reasons, command)

    def assert_passes(self, *commands: str) -> None:
        for command in commands:
            self.assertEqual(self.reasons(command), "", command)


class Alone(PushCase):
    def test_push_stands_alone(self) -> None:
        self.assert_passes(
            "git push",
            "git push -u origin HEAD",
            "git push origin feat/x 2>&1",
            "git push # to the branch",
        )

    def test_other_shapes_are_denied(self) -> None:
        for command in (
            "git status && git push",
            "git push; git status",
            "git push | tee log",
            "cd . && git push",
            "git -C . push",
            "git -c a.b=c push",
            "sh -c 'git push'",
            "bash -lc 'git push origin HEAD'",
            "eval git push",
            "GIT_TRACE=1 git push",
            "env git push",
            "sudo -u me git push",
            "timeout 5 git push",
            "/usr/bin/git push",
            "git push > log",
            "if true; then git push; fi",
            "echo $(git push)",
        ):
            with self.subTest(command=command):
                self.assert_denied(command, "only command of its call")

    def test_the_denial_names_the_call_that_works(self) -> None:
        self.assert_denied("git add a && git push -u origin HEAD", "`git push -u origin HEAD`")
        (self.repo / "sub").mkdir()
        self.assert_denied("cd sub && git push", f"`cd {self.repo / 'sub'}`")

    def test_text_about_a_push_passes(self) -> None:
        self.assert_passes(
            "echo 'git push origin main'",
            "git commit -m 'docs: explain git push'",
            "cat > notes <<'EOF'\ngit push origin main\nit's done\nEOF",
            "grep -r push . # git push --force",
            "git stash push",
        )

    def test_text_that_cannot_be_split(self) -> None:
        self.assert_denied("git push 'origin", "cannot be read")
        self.assert_passes("echo 'open quote")


class Flags(PushCase):
    def test_denied_flags(self) -> None:
        for flags in (
            "--all",
            "--branches",
            "--mirror",
            "--no-verify",
            "--force",
            "--forc",
            "-f",
            "-uf",
        ):
            with self.subTest(flags=flags):
                self.assert_denied(f"git push {flags} origin feat/x", "is denied")

    def test_similar_flags_pass(self) -> None:
        self.assert_passes(
            "git push --force-with-lease origin feat/x",
            "git push --force-if-includes --force-with-lease origin feat/x",
            "git push --atomic origin feat/x",
            "git push -u origin feat/x",
            "git push -o ci.skip-if-fast origin feat/x",
            "git push --follow-tags origin feat/x",
        )

    def test_plus_forces(self) -> None:
        self.assert_denied("git push origin +feat/x", "--force-with-lease")


class Target(PushCase):
    def test_default_branch(self) -> None:
        for spec in (
            "trunk",
            "main",
            "master",
            "HEAD:main",
            "HEAD:trunk",
            "feat/x:refs/heads/trunk",
            ":main",
            "--delete main",
            "-d trunk",
            "--force-with-lease trunk",
            "refs/heads/*:refs/heads/*",
            ":",
        ):
            with self.subTest(spec=spec):
                self.assert_denied(f"git push origin {spec}")

    def test_similar_names_pass(self) -> None:
        self.assert_passes(
            "git push origin HEAD:feat/main-menu",
            "git push origin feat/main-menu",
            "git push origin main:feat/x",
            "git push origin --delete feat/x",
            "git push origin tag main",
        )

    def test_bare_push_and_head_on_the_default_branch(self) -> None:
        self.git("switch", "--quiet", "trunk")
        for command in ("git push", "git push origin HEAD", "git push origin @"):
            with self.subTest(command=command):
                self.assert_denied(command, "default branch")
        self.assert_passes("git push --tags", "git push origin v1.0.0")

    def test_bare_push_follows_the_upstream(self) -> None:
        self.git("config", "push.default", "upstream")
        self.git("branch", "--set-upstream-to=origin/trunk")
        self.assert_denied("git push", "default branch")
        self.git("config", "push.default", "simple")
        self.assert_passes("git push")

    def test_variable_in_a_ref(self) -> None:
        for spec in ('"$BRANCH"', "HEAD:$B", '"$(git branch --show-current)"', "`x`"):
            with self.subTest(spec=spec):
                self.assert_denied(f"git push origin {spec}", "or use HEAD")


class HiddenShapes(PushCase):
    def test_shell_options_in_front_of_c(self) -> None:
        for shell in (
            "bash -euo pipefail -c",
            "bash -o pipefail -c",
            "sh +o posix -ec",
            "bash -c -o pipefail",
            "bash --rcfile x -c",
        ):
            with self.subTest(shell=shell):
                self.assert_denied(f"{shell} 'git push origin main'", "default branch")
        self.assert_passes(
            "bash -euo pipefail -c 'git status'", "bash -euo pipefail run.sh -c 'git push'"
        )

    def test_braces_expand_to_refs(self) -> None:
        for command in (
            "git push origin HEAD:{main,foo}",
            "git push origin {main,foo}",
            "git push origin HEAD:ma{in,}",
            "git push origin x --{force,tags}",
            "git push origin @{main,foo}",
        ):
            with self.subTest(command=command):
                self.assert_denied(command, "Write the branch name out")
        self.assert_passes(
            "git push origin @{u}:feat/x", "git push origin 'HEAD@{1}:refs/heads/feat/x'"
        )

    def test_a_shift_is_no_heredoc(self) -> None:
        for first in (
            "echo $((1 << n))",
            'echo "$((1<<n))"',
            "((x = 1 << n))",
            "for ((i = 0; i < 1 << n; i++)); do :; done",
            "echo $(( (1 << n) + 1 ))",
        ):
            with self.subTest(first=first):
                self.assert_denied(f"{first}\ngit push origin main", "default branch")
                self.assert_passes(f"{first}\ngit status")
        self.assert_passes("echo $((1 << 2)); cat <<n\ngit push origin main\nn")
        self.assert_denied("echo $((echo a); git push origin main)", "default branch")

    def test_the_way_after_an_unknown_cd(self) -> None:
        self.assert_denied("cd $X && git push", "`cd <path>`")


class Remarks(PushCase):
    def test_options_that_name_a_program(self) -> None:
        for option in ("--receive-pack=x", "--exec=x", "--receive-pack x", "--exec x", "--rece=x"):
            with self.subTest(option=option):
                self.assert_denied(f"git push {option} origin feat/x", "is denied")
        self.assert_passes("git push --recurse-submodules=check origin feat/x")

    def test_an_escaped_character_starts_no_comment(self) -> None:
        self.assert_denied("echo \\ # ; git push --force origin main", "is denied")
        self.assert_passes("echo \\# git push origin main", "ls # ; git push origin main")


class Parser(unittest.TestCase):
    def test_commands_heredocs_and_redirections(self) -> None:
        parsed = _command.parse("cat <<-A >out\n\tit's\n\tA\nls && wc -l <in")
        self.assertEqual([c.words for c in parsed.commands], [["cat"], ["ls"], ["wc", "-l"]])
        self.assertEqual(parsed.heredocs, ["it's"])
        self.assertEqual(parsed.commands[2].redirects, [("<", "in")])

    def test_a_wrapper_without_a_command_is_the_program(self) -> None:
        self.assertEqual(_command.parse("env").commands[0].words, ["env"])


class Program(RepositoryCase):
    def test_deny_and_pass(self) -> None:
        denied = run_hook(
            "push_guard.py",
            payload("Bash", str(self.repo), command="git push origin main"),
        )
        output = json.loads(denied.stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("guardrails: push guard:", output["permissionDecisionReason"])
        passed = run_hook("push_guard.py", payload("Bash", str(self.repo), command="ls"))
        self.assertEqual((passed.returncode, passed.stdout), (0, ""))

    def test_broken_input_fails_loudly(self) -> None:
        for text in ("", "not json", "[]", '{"tool_name": "Bash"}'):
            with self.subTest(text=text):
                result = run_hook("push_guard.py", text)
                self.assertEqual(result.returncode, 1)
                self.assertIn("guardrails: push guard failed:", result.stderr)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
