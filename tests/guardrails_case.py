# SPDX-License-Identifier: Apache-2.0
"""What the tests of the guardrail hooks share: a temporary repository and the calls."""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
HOOKS = ROOT / "plugins" / "guardrails" / "hooks"
sys.path.insert(0, str(HOOKS))

import _hook  # noqa: E402 - after the path above
import git_repository  # noqa: E402


class RepositoryCase(unittest.TestCase):
    """A repository on a feature branch whose default branch is `trunk`, without network."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.enterContext(git_repository.clean_environment())
        environment = mock.patch.dict(
            os.environ,
            {
                "HOME": str(self.home),
                "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1",
                "GUARDRAILS_COMMIT_SIGNOFF": "",
                "GUARDRAILS_COMMIT_SIGNATURE": "",
            },
        )
        environment.start()
        self.addCleanup(environment.stop)
        self.repo = self.home / "repo"
        self.repo.mkdir()
        self.git("init", "--quiet", "--initial-branch=trunk")
        self.git("config", "user.name", "Jane Doe")
        self.git("config", "user.email", "jane@example.com")
        self.git("config", "commit.gpgsign", "false")
        self.git("commit", "--quiet", "--allow-empty", "-m", "chore: start")
        self.git("remote", "add", "origin", str(self.home / "origin.git"))
        self.git("update-ref", "refs/remotes/origin/trunk", "HEAD")
        self.git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/trunk")
        self.git("switch", "--quiet", "--create", "feat/main-menu")

    def git(self, *args: str) -> None:
        subprocess.run(["git", "-C", str(self.repo), *args], check=True, capture_output=True)

    def file(self, name: str, content: str = "x\n") -> Path:
        path = self.repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def call(self, command: str = "", tool: str = "Bash", path: str = "") -> _hook.Call:
        paths = [path] if path else []
        return _hook.Call(tool=tool, cwd=str(self.repo), command=command, paths=paths)


def run_hook(name: str, text: str) -> subprocess.CompletedProcess[str]:
    """Runs a hook as Claude Code does: JSON in, JSON out."""
    return subprocess.run(
        [sys.executable, str(HOOKS / name)],
        input=text,
        capture_output=True,
        text=True,
        check=False,
    )


def payload(tool: str, cwd: str, **tool_input: str) -> str:
    return json.dumps({"tool_name": tool, "cwd": cwd, "tool_input": tool_input})


def codex_payload(tool: str, cwd: str, command: str) -> str:
    """The input of a `PreToolUse` hook of Codex, for `Bash` or `apply_patch`."""
    return payload(tool, cwd, command=command)


def antigravity_payload(tool: str, cwd: str, **args: str) -> str:
    return json.dumps({"toolCall": {"name": tool, "args": args}, "cwd": cwd})


def patch(*lines: str) -> str:
    return "\n".join(["*** Begin Patch", *lines, "*** End Patch"])


# Put together at run time, so that no scanner finds a secret in this repository.
PRIVATE_KEY = "-----BEGIN " + "OPENSSH PRIVATE KEY-----\n"
GITHUB_TOKEN = "ghp_" + "a1B2c3D4e5F6g7H8i9J0" * 2
