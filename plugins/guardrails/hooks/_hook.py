# SPDX-License-Identifier: Apache-2.0
"""What every guardrail hook does: read the call, answer with a denial or nothing.

A hook never asks. A crash prints one line and exits with 1, and hooks.json says whether
the call is then blocked.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field


@dataclass
class Call:
    """The tool call that the hook judges."""

    tool: str
    cwd: str
    command: str
    path: str


@dataclass
class Verdict:
    # Why the call is denied and the way that works. Empty lets the call through.
    reasons: list[str] = field(default_factory=list)
    # A line for the person, shown with or without a denial.
    notes: list[str] = field(default_factory=list)


def read_call(text: str) -> Call:
    data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("tool_input"), dict):
        raise ValueError("the input is not a tool call")
    fields = data["tool_input"]
    return Call(
        tool=str(data["tool_name"]),
        cwd=str(data.get("cwd") or "."),
        command=str(fields.get("command") or ""),
        path=str(fields.get("file_path") or fields.get("notebook_path") or ""),
    )


def answer(name: str, verdict: Verdict) -> str:
    output: dict[str, object] = {}
    if verdict.reasons:
        reasons = "\n".join(dict.fromkeys(verdict.reasons))
        output["hookSpecificOutput"] = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": f"guardrails: {name}: {reasons}",
        }
    if verdict.notes:
        output["systemMessage"] = "\n".join(f"guardrails: {note}" for note in verdict.notes)
    return json.dumps(output) if output else ""


# The hooks only read a repository: they run no program that it configures and fetch nothing.
SAFE_CONFIG = ("-c", "core.fsmonitor=false", "-c", "core.hooksPath=/dev/null")
# GIT_ALLOW_PROTOCOL also holds for a git that does not know GIT_NO_LAZY_FETCH.
SAFE_ENVIRONMENT = {"GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": "none"}


def git_output(directory: str, *args: str) -> str | None:
    """Returns what a git command prints, or None when it fails."""
    try:
        result = subprocess.run(
            ["git", "-C", directory, *SAFE_CONFIG, *args],
            env={**os.environ, **SAFE_ENVIRONMENT},
            capture_output=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    # Decoded from bytes: text mode would turn a lone carriage return into a line break.
    return result.stdout.decode("utf-8", errors="replace").strip()


def run(name: str, judge: Callable[[Call], Verdict]) -> int:
    try:
        output = answer(name, judge(read_call(sys.stdin.read())))
    except Exception as error:  # every failure has to reach the person
        print(f"guardrails: {name} failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    if output:
        print(output)
    return 0
