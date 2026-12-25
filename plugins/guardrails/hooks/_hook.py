# SPDX-License-Identifier: Apache-2.0
"""What every guardrail hook does: read the call of its program and answer it.

The first argument of a hook names the program: `claude` (default), `codex`, `antigravity`
or `copilot`. A hook never asks. A crash prints one line and exits with 1, and the hook file
of the program says whether the call is then blocked.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from urllib.parse import unquote_to_bytes


@dataclass
class Call:
    """The tool call that the hook judges."""

    tool: str
    cwd: str
    command: str
    # A file tool names one path, a patch of Codex or Copilot can name several.
    paths: list[str]


@dataclass
class Verdict:
    # Why the call is denied and the way that works. Empty lets the call through.
    reasons: list[str] = field(default_factory=list)
    # A line for the person, shown with or without a denial.
    notes: list[str] = field(default_factory=list)


PROGRAMS = ("claude", "codex", "antigravity", "copilot")

# The lines of a patch of Codex that name a file. Codex trims such a line, so this does too.
PATCH_PATHS = ("*** Add File: ", "*** Update File: ", "*** Delete File: ", "*** Move to: ")
# The file tools of Antigravity with the name the guards know.
ANTIGRAVITY_FILES = {"read_file": "Read", "write_file": "Edit", "edit_file": "Edit"}


def needed(fields: dict[str, object], key: str) -> str:
    """Returns a field that the guard cannot judge the call without."""
    value = fields.get(key)
    if not isinstance(value, str) or not value:
        raise ValueError(f"the call has no {key}")
    return value


def patch_paths(patch: str) -> list[str]:
    """Returns every file that a patch adds, changes, deletes or moves to."""
    paths = [
        line.strip().removeprefix(prefix)
        for line in patch.split("\n")
        for prefix in PATCH_PATHS
        if line.strip().startswith(prefix)
    ]
    if not paths:
        raise ValueError("the patch names no file")
    return paths


def opened_path(path: str) -> str:
    """Returns the file that a file tool of Antigravity opens for its `Path`.

    The tool takes a path, which it reads as written, or a `file://` address, which it
    decodes once.
    """
    if not re.match(r"[A-Za-z][A-Za-z0-9+.-]*://", path):
        return path
    address = re.fullmatch(r"file://(?i:localhost)?(/.*)", path, re.DOTALL)
    if address is None:
        raise ValueError("the path is an address that the guard cannot read")
    return os.fsdecode(unquote_to_bytes(address[1]))


def copilot_patches(tool_input: object) -> list[str]:
    """Returns the patch texts of an `Edit` call of Copilot.

    The input of `apply_patch` is not documented: a patch is taken as the input itself or as
    a value that starts like a patch.
    """
    if isinstance(tool_input, str):
        return [tool_input]
    values = tool_input.values() if isinstance(tool_input, dict) else ()
    return [v for v in values if isinstance(v, str) and v.startswith("*** Begin Patch")]


def copilot_call(data: dict[str, object]) -> Call:
    """Returns the call of a `PreToolUse` hook of Copilot."""
    cwd = needed(data, "cwd")
    tool = needed(data, "tool_name")
    if tool not in ("Bash", "Read", "Write", "Edit"):
        raise ValueError(f"unknown tool {tool}")
    fields = data.get("tool_input")
    if isinstance(fields, str):
        # The arguments can be a JSON string. Another string can be a patch.
        try:
            decoded = json.loads(fields)
        except json.JSONDecodeError:
            decoded = None
        if isinstance(decoded, dict):
            fields = decoded
    if tool == "Edit":
        # A path and a patch can name different files, so both are judged.
        paths = [path for patch in copilot_patches(fields) for path in patch_paths(patch)]
        if isinstance(fields, dict) and "path" in fields:
            paths.insert(0, needed(fields, "path"))
        if not paths:
            raise ValueError("the call has no path and no patch")
        return Call("Edit", cwd, "", paths)
    if not isinstance(fields, dict):
        raise ValueError("the input is not a tool call")
    if tool == "Bash":
        return Call("Bash", cwd, needed(fields, "command"), [])
    return Call(tool, cwd, "", [needed(fields, "path")])


def read_call(text: str, program: str = "claude") -> Call:
    """Returns the call of a program with the names that the guards know."""
    if program not in PROGRAMS:
        raise ValueError(f"unknown program {program}")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("the input is not a tool call")
    if program == "copilot":
        return copilot_call(data)
    call = data.get("toolCall") if program == "antigravity" else data
    key = "args" if program == "antigravity" else "tool_input"
    if not isinstance(call, dict) or not isinstance(call.get(key), dict):
        raise ValueError("the input is not a tool call")
    fields = call[key]
    if program == "claude":
        cwd = str(data.get("cwd") or ".")
        path = str(fields.get("file_path") or fields.get("notebook_path") or "")
        command = str(fields.get("command") or "")
        return Call(str(data["tool_name"]), cwd, command, [path] if path else [])
    # Antigravity runs a hook in the plugin folder, so no other folder can stand in.
    cwd = needed(data, "cwd")
    if program == "codex":
        tool = str(data["tool_name"])
        if tool == "Bash":
            return Call("Bash", cwd, needed(fields, "command"), [])
        if tool == "apply_patch":
            return Call("Edit", cwd, "", patch_paths(needed(fields, "command")))
    else:
        tool = str(call["name"])
        if tool == "run_command":
            return Call("Bash", cwd, needed(fields, "CommandLine"), [])
        if tool in ANTIGRAVITY_FILES:
            return Call(ANTIGRAVITY_FILES[tool], cwd, "", [opened_path(needed(fields, "Path"))])
    raise ValueError(f"unknown tool {tool}")


def answer(name: str, verdict: Verdict, program: str = "claude") -> str:
    reason = ""
    if verdict.reasons:
        reason = f"guardrails: {name}: " + "\n".join(dict.fromkeys(verdict.reasons))
    notes = "\n".join(f"guardrails: {note}" for note in verdict.notes)
    if program == "copilot":
        # Never `allow`: it would skip the prompt of Copilot. Without a denial the output
        # stays empty, so a note goes to stderr.
        if reason:
            text = "\n".join(filter(None, (reason, notes)))
            return json.dumps({"permissionDecision": "deny", "permissionDecisionReason": text})
        if notes:
            print(notes, file=sys.stderr)
        return ""
    if program == "antigravity":
        # Antigravity has one text field, for the denial and the note.
        output: dict[str, object] = {"decision": "deny" if reason else "allow"}
        if reason or notes:
            output["reason"] = "\n".join(filter(None, (reason, notes)))
        return json.dumps(output)
    output = {}
    if reason:
        output["hookSpecificOutput"] = {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    if notes:
        output["systemMessage"] = notes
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
    program = sys.argv[1] if len(sys.argv) > 1 else "claude"
    try:
        output = answer(name, judge(read_call(sys.stdin.read(), program)), program)
    except Exception as error:  # every failure has to reach the person
        print(f"guardrails: {name} failed: {type(error).__name__}: {error}", file=sys.stderr)
        return 1
    if output:
        print(output)
    return 0
