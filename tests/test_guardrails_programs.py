# SPDX-License-Identifier: Apache-2.0
"""Runs the hook commands of Codex, Antigravity and Copilot as each program does, with its input."""

import contextlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Iterable
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins/guardrails/hooks"))

import _hook
from guardrails_case import (
    PRIVATE_KEY,
    ROOT,
    RepositoryCase,
    antigravity_payload,
    codex_payload,
    patch,
)

PLUGIN = ROOT / "plugins" / "guardrails"
BLOCKING = ("push_guard.py", "secret_guard.py")


class ProgramCase(RepositoryCase):
    """One program: its hook file, its input and how it reads the answer of a hook."""

    hook_file: ClassVar[str]

    def payload(self, kind: str, value: str) -> tuple[str, str]:
        """Returns the tool name and the input for a `shell`, `write` or `read` call."""
        raise NotImplementedError

    def denial(self, result: subprocess.CompletedProcess[str]) -> str:
        """Returns why the program refuses the call, or nothing when the call runs."""
        raise NotImplementedError

    def hooks(self) -> list[tuple[str, str]]:
        """Returns matcher and command of every hook in the file of the program."""
        data = json.loads((PLUGIN / self.hook_file).read_text(encoding="utf-8"))
        groups = data.get("hooks") or data["guardrails"]
        # Copilot has the command in the entry itself, not in a list below it.
        return [
            (entry["matcher"], entry.get("hooks", [entry])[0]["command"])
            for entry in groups["PreToolUse"]
        ]

    def run_command(
        self, command: str, text: str, plugin: Path = PLUGIN, path: str = ""
    ) -> subprocess.CompletedProcess[str]:
        path = path or os.pathsep.join([str(Path(sys.executable).parent), os.environ["PATH"]])
        return subprocess.run(
            ["/bin/sh", "-c", command],
            input=text,
            env={**os.environ, "PATH": path, "PLUGIN_ROOT": str(plugin)},
            cwd=plugin if self.hook_file == "hooks.json" else self.repo,
            capture_output=True,
            text=True,
            timeout=30,
            check=False,
        )

    def reasons(self, kind: str, value: str) -> str:
        return self.judged(*self.payload(kind, value))

    def judged(self, tool: str, text: str) -> str:
        found = [
            self.denial(self.run_command(command, text))
            for matcher, command in self.hooks()
            if re.search(matcher, tool)
        ]
        self.assertTrue(found, f"no hook matches {tool}")
        return "\n".join(filter(None, found))

    def assert_refused(self, calls: Iterable[tuple[str, str]]) -> None:
        for kind, value in calls:
            with self.subTest(kind=kind, value=value):
                self.assertIn("guardrails:", self.reasons(kind, value))

    def assert_passes(self, calls: Iterable[tuple[str, str]]) -> None:
        for kind, value in calls:
            with self.subTest(kind=kind, value=value):
                self.assertEqual(self.reasons(kind, value), "")

    def assert_failures(self, text: str, plugin: Path = PLUGIN, path: str = "") -> None:
        """A failing push or secret guard blocks the call, a failing commit guard does not."""
        for _, command in self.hooks():
            with self.subTest(command=command):
                result = self.run_command(command, text, plugin, path)
                if any(name in command for name in BLOCKING):
                    self.assertIn("the hook failed", self.denial(result))
                else:
                    self.assertEqual(self.denial(result), "")


class Shared:
    """The tests that every program runs. A mixin, so that unittest runs no bare base class."""

    def test_refused(self: ProgramCase) -> None:  # type: ignore[misc]
        self.assert_refused(
            [
                ("shell", "git push origin trunk"),
                ("shell", "gh auth token"),
                ("shell", "git commit --no-verify -m 'chore: x'"),
                ("write", ".env"),
            ]
        )

    def test_let_through(self: ProgramCase) -> None:  # type: ignore[misc]
        self.assert_passes(
            [("shell", "ls"), ("shell", "git push -u origin HEAD"), ("write", "a.txt")]
        )

    def test_broken_input(self: ProgramCase) -> None:  # type: ignore[misc]
        for text in ("", "null", "{}"):
            self.assert_failures(text)

    def test_missing_script(self: ProgramCase) -> None:  # type: ignore[misc]
        with tempfile.TemporaryDirectory() as folder:
            plugin = Path(folder) / "guardrails"
            shutil.copytree(PLUGIN, plugin)
            for script in (plugin / "hooks").glob("*_guard.py"):
                script.unlink()
            self.assert_failures(self.payload("shell", "ls")[1], plugin=plugin)

    def test_no_python(self: ProgramCase) -> None:  # type: ignore[misc]
        with tempfile.TemporaryDirectory() as folder:
            self.assert_failures(self.payload("shell", "ls")[1], path=folder)


class Codex(Shared, ProgramCase):
    hook_file = "hooks/codex.json"

    def payload(self, kind: str, value: str) -> tuple[str, str]:
        if kind == "shell":
            return "Bash", codex_payload("Bash", str(self.repo), value)
        if kind == "write":
            value = patch(f"*** Add File: {value}", "+x")
        return "apply_patch", codex_payload("apply_patch", str(self.repo), value)

    def denial(self, result: subprocess.CompletedProcess[str]) -> str:
        if result.returncode == 2:
            return result.stderr
        if result.returncode != 0 or not result.stdout:
            return ""
        output = json.loads(result.stdout).get("hookSpecificOutput", {})
        return str(output.get("permissionDecisionReason", ""))

    def test_every_file_of_a_patch(self) -> None:
        self.assert_refused(
            [
                ("patch", patch("*** Add File: a.txt", "+x", "*** Update File: .env", "@@", "+x")),
                ("patch", patch("*** Update File: a.txt", "*** Move to: .env", "@@", "+x")),
                ("patch", patch("*** Delete File: .env")),
                ("patch", patch("  *** Add File: .env  ", "+x")),
            ]
        )


class Antigravity(Shared, ProgramCase):
    hook_file = "hooks.json"

    def payload(self, kind: str, value: str) -> tuple[str, str]:
        if kind == "shell":
            return "run_command", antigravity_payload(
                "run_command", str(self.repo), CommandLine=value
            )
        tool = {"write": "write_file", "read": "read_file", "edit": "edit_file"}[kind]
        return tool, antigravity_payload(tool, str(self.repo), Path=str(self.repo / value))

    def denial(self, result: subprocess.CompletedProcess[str]) -> str:
        # Antigravity lets the call run after a crash and after output that it cannot read.
        if result.returncode != 0 or not result.stdout:
            return ""
        output = json.loads(result.stdout)
        return str(output["reason"]) if output["decision"] == "deny" else ""

    def test_file_tools(self) -> None:
        self.assert_refused([("read", ".env"), ("edit", ".env")])
        self.assert_passes([("read", "a.txt"), ("edit", "a.txt")])

    def path_reasons(self, tool: str, path: str) -> str:
        return self.judged(tool, antigravity_payload(tool, str(self.repo), Path=path))

    def test_address_of_a_secret_file(self) -> None:
        deploy = self.home / ".ssh" / "deploy"
        deploy.parent.mkdir()
        deploy.write_text("x\n")
        self.file(".env")
        key = self.file("server.pem", PRIVATE_KEY)
        link = self.repo / "link.txt"
        link.symlink_to(".env")
        env = f"{self.repo}/%2Eenv"
        paths = [
            f"file://{deploy}",
            f"file://{key}",
            f"file://{link}",
            f"file://{self.repo}/.env",
            f"file://{env}",
            f"file://localhost{env}",
            f"file://LocalHost{env}",
            f"file://{self.repo}%2F%2Eenv",
        ]
        for tool in ("read_file", "write_file", "edit_file"):
            for path in paths:
                with self.subTest(tool=tool, path=path):
                    self.assertIn("is a secret file", self.path_reasons(tool, path))

    def test_address_of_another_file(self) -> None:
        for path in (f"file://{self.repo}/a.txt", f"file://localhost{self.repo}/a%20b.txt"):
            with self.subTest(path=path):
                self.assertEqual(self.path_reasons("read_file", path), "")
        # A plain path is not decoded, so this names another file than `.env`.
        self.assertEqual(self.path_reasons("read_file", f"{self.repo}/%2Eenv"), "")

    def test_address_that_the_guard_cannot_read(self) -> None:
        for path in (
            f"file://otherhost{self.repo}/a.txt",
            f"FILE://{self.repo}/a.txt",
            "file://a.txt",
            "https://example.com/a.txt",
        ):
            with self.subTest(path=path):
                self.assertIn("the hook failed", self.path_reasons("read_file", path))


def copilot_payload(tool: str, cwd: str, tool_input: object) -> str:
    return json.dumps({"tool_name": tool, "cwd": cwd, "tool_input": tool_input})


class Copilot(Shared, ProgramCase):
    hook_file = "hooks/copilot.json"

    def payload(self, kind: str, value: str) -> tuple[str, str]:
        if kind == "shell":
            return "Bash", copilot_payload("Bash", str(self.repo), {"command": value})
        if kind == "patch":
            return "Edit", copilot_payload("Edit", str(self.repo), value)
        tool = {"write": "Write", "read": "Read", "edit": "Edit"}[kind]
        return tool, copilot_payload(tool, str(self.repo), {"path": value})

    def denial(self, result: subprocess.CompletedProcess[str]) -> str:
        # Every exit code but 0 denies the call.
        if result.returncode != 0:
            return f"the hook failed with {result.returncode}: {result.stderr}"
        if not result.stdout:
            return ""
        output = json.loads(result.stdout)
        self.assertEqual(output["permissionDecision"], "deny")
        return str(output["permissionDecisionReason"])

    def test_file_tools(self) -> None:
        self.assert_refused([("read", ".env"), ("edit", ".env")])
        self.assert_passes([("read", "a.txt"), ("edit", "a.txt")])

    def test_patch(self) -> None:
        second = patch("*** Add File: a.txt", "+x", "*** Update File: .env", "@@", "+x")
        other = patch("*** Add File: a.txt", "+x")
        self.assert_refused([("patch", second)])
        self.assert_passes([("patch", other)])
        for tool_input, refused in (
            ({"input": second}, True),
            (json.dumps({"input": second}), True),
            ({"input": other}, False),
        ):
            with self.subTest(tool_input=tool_input):
                text = copilot_payload("Edit", str(self.repo), tool_input)
                reason = self.judged("Edit", text)
                self.assertEqual("is a secret file" in reason, refused, reason)

    def test_a_path_and_a_patch_are_both_judged(self) -> None:
        secret = patch("*** Update File: .env", "@@", "+x")
        other = patch("*** Add File: a.txt", "+x")
        for tool_input, refused in (
            ({"path": "a.txt", "input": secret}, True),
            ({"path": ".env", "input": other}, True),
            ({"path": "a.txt", "input": other}, False),
        ):
            with self.subTest(tool_input=tool_input):
                text = copilot_payload("Edit", str(self.repo), tool_input)
                reason = self.judged("Edit", text)
                self.assertEqual("is a secret file" in reason, refused, reason)

    def test_arguments_as_a_json_string(self) -> None:
        for tool, arguments in (("Bash", {"command": "gh auth token"}), ("Read", {"path": ".env"})):
            with self.subTest(tool=tool):
                text = copilot_payload(tool, str(self.repo), json.dumps(arguments))
                self.assertIn("guardrails: secret guard:", self.judged(tool, text))

    def test_file_tool_without_a_path(self) -> None:
        for tool in ("Read", "Write", "Edit"):
            for tool_input in ({}, {"path": ""}, {"file_path": "a.txt"}, "a.txt"):
                with self.subTest(tool=tool, tool_input=tool_input):
                    text = copilot_payload(tool, str(self.repo), tool_input)
                    self.assertIn("the hook failed with 1", self.judged(tool, text))

    def test_a_note_without_a_denial_goes_to_stderr(self) -> None:
        verdict = _hook.Verdict(notes=["a note"])
        with contextlib.redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(_hook.answer("secret guard", verdict, "copilot"), "")
        self.assertEqual(errors.getvalue(), "guardrails: a note\n")

    def test_a_note_is_part_of_a_denial(self) -> None:
        verdict = _hook.Verdict(reasons=["no"], notes=["a note"])
        self.assertEqual(
            json.loads(_hook.answer("secret guard", verdict, "copilot")),
            {
                "permissionDecision": "deny",
                "permissionDecisionReason": "guardrails: secret guard: no\nguardrails: a note",
            },
        )


class ReadCall(unittest.TestCase):
    def test_what_a_guard_cannot_judge_raises(self) -> None:
        cases = [
            ("codex", codex_payload("Bash", ".", "")),
            ("codex", codex_payload("apply_patch", ".", patch("+x"))),
            ("codex", codex_payload("view_image", ".", "a")),
            ("antigravity", antigravity_payload("run_command", ".")),
            ("antigravity", antigravity_payload("write_file", ".", File="a")),
            ("antigravity", antigravity_payload("manage_task", ".", Input="a")),
            # Without `cwd` the guard would judge the folder it runs in.
            ("codex", codex_payload("Bash", "", "git push")),
            ("codex", json.dumps({"tool_name": "Bash", "tool_input": {"command": "git push"}})),
            ("antigravity", antigravity_payload("run_command", "", CommandLine="git push")),
            (
                "antigravity",
                json.dumps({"toolCall": {"name": "run_command", "args": {"CommandLine": "ls"}}}),
            ),
            ("cursor", codex_payload("Bash", ".", "ls")),
            ("copilot", copilot_payload("Bash", ".", {"command": ""})),
            ("copilot", copilot_payload("Bash", ".", "ls")),
            ("copilot", copilot_payload("Bash", "", {"command": "ls"})),
            ("copilot", copilot_payload("Edit", ".", patch("+x"))),
            ("copilot", copilot_payload("Edit", ".", {"old_str": "a"})),
            ("copilot", copilot_payload("Grep", ".", {"path": "a"})),
        ]
        for program, text in cases:
            with self.subTest(program=program, text=text), self.assertRaises(ValueError):
                _hook.read_call(text, program)

    def test_note_of_antigravity(self) -> None:
        verdict = _hook.Verdict(notes=["a note"])
        self.assertEqual(
            json.loads(_hook.answer("secret guard", verdict, "antigravity")),
            {"decision": "allow", "reason": "guardrails: a note"},
        )


if __name__ == "__main__":
    unittest.main()
