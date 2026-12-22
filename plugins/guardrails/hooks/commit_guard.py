# SPDX-License-Identifier: Apache-2.0
"""Denies a `git commit` that skips a check or breaks the commit rules.

The sign-off and the signature are required. GUARDRAILS_COMMIT_SIGNOFF=off and
GUARDRAILS_COMMIT_SIGNATURE=off turn them off.
"""

from __future__ import annotations

import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import _command
import _hook
import commit_msg

# Long options that take a value, and those this hook looks for.
VALUE_OPTIONS = (
    "--message",
    "--file",
    "--reuse-message",
    "--reedit-message",
    "--fixup",
    "--squash",
    "--author",
    "--date",
    "--template",
    "--trailer",
    "--cleanup",
    "--pathspec-from-file",
)
FLAG_OPTIONS = (
    "--all",
    "--amend",
    "--dry-run",
    "--include",
    "--interactive",
    "--no-edit",
    "--no-gpg-sign",
    "--no-signoff",
    "--no-verbose",
    "--no-verify",
    "--only",
    "--patch",
    "--signoff",
    "--gpg-sign",
)
SHORT_VALUE = {
    "m": "--message",
    "F": "--file",
    "C": "--reuse-message",
    "c": "--reedit-message",
    "t": "--template",
}
SHORT_FLAG = {
    "a": "--all",
    "n": "--no-verify",
    "s": "--signoff",
    "i": "--include",
    "o": "--only",
    "p": "--patch",
}

HEREDOC_MESSAGE = re.compile(r"^\$\(\s*cat\s*<<\s*__heredoc(\d+)__\s*\)$")
EXPANSION = re.compile(r"\$[A-Za-z_{(]|`")
FALSE = ("false", "no", "off", "0", "")


@dataclass
class Commit:
    """The options of one `git commit`."""

    # Each option in its long form with its value, in order.
    options: list[tuple[str, str]] = field(default_factory=list)
    paths: list[str] = field(default_factory=list)

    def has(self, name: str) -> bool:
        return any(option == name for option, _ in self.options)

    def values(self, name: str) -> list[str]:
        return [value for option, value in self.options if option == name]


def long_name(word: str) -> str:
    """Returns the option that git reads from a long option or its abbreviation."""
    known = VALUE_OPTIONS + FLAG_OPTIONS
    if word in known:
        return word
    if word.startswith("--no-gpg"):
        return "--no-gpg-sign"
    if word.startswith("--no-veri"):
        return "--no-verify"
    matches = [option for option in known if option.startswith(word)]
    return matches[0] if len(matches) == 1 else word


def read_commit(args: list[str]) -> Commit:
    commit = Commit()
    index = 0
    while index < len(args):
        word = args[index]
        index += 1
        if word == "--":
            commit.paths.extend(args[index:])
            break
        if word.startswith("--"):
            name, equals, value = word.partition("=")
            name = long_name(name)
            if name in VALUE_OPTIONS and not equals and index < len(args):
                value = args[index]
                index += 1
            commit.options.append((name, value))
        elif word.startswith("-") and len(word) > 1:
            for position, char in enumerate(word[1:], start=1):
                rest = word[position + 1 :]
                if char in SHORT_VALUE:
                    if not rest and index < len(args):
                        rest = args[index]
                        index += 1
                    commit.options.append((SHORT_VALUE[char], rest))
                    break
                if char in "Su":
                    name = "--gpg-sign" if char == "S" else "--untracked-files"
                    commit.options.append((name, rest))
                    break
                commit.options.append((SHORT_FLAG.get(char, f"-{char}"), ""))
        else:
            commit.paths.append(word)
    return commit


def message(
    commit: Commit, command: _command.Command, bodies: list[str], path: str | None
) -> str | None:
    """Returns the message of a commit, or None when the text does not hold it."""
    parts = []
    for value in commit.values("--message"):
        found = HEREDOC_MESSAGE.match(value.strip())
        if found:
            parts.append(bodies[int(found.group(1))])
        elif EXPANSION.search(value.split("\n", 1)[0]):
            return None
        else:
            parts.append(value)
    if parts:
        return "\n\n".join(parts)
    for name in commit.values("--file")[-1:]:
        if name == "-":
            for operator, target in command.redirects:
                found = _command.HEREDOC_WORD.fullmatch(target)
                if found:
                    return bodies[int(found.group(1))]
                if operator == "<<<" and not EXPANSION.search(target):
                    return target
            return None
        name = os.path.expanduser(name)
        if path is None and not os.path.isabs(name):
            return None
        try:
            return Path(path or "", name).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None
    return None


def trailers(commit: Commit) -> list[str]:
    """Returns the lines that `--trailer` adds, written as `Key: value`."""
    lines = []
    for value in commit.values("--trailer"):
        parts = re.split("[:=]", value, maxsplit=1)
        lines.append(": ".join(part.strip() for part in parts))
    return lines


def message_problems(commit: Commit, text: str | None) -> list[str]:
    """Checks the message and its trailers. Without a message, the trailers alone."""
    added = trailers(commit)
    if added:
        text = "\n\n".join(["chore: trailers" if text is None else text, "\n".join(added)])
    if text is None:
        return []
    return [
        f"{problem}. Leave that line out."
        if "attribution" in problem or "generated-by" in problem
        else f"{problem}. Write the message as `type(scope): what changed`."
        for problem in commit_msg.check_subject(text)
    ]


def bypasses(commit: Commit, configs: list[str]) -> list[str]:
    problems = [
        f"{name} (also -n and short forms) skips a check and is denied. Commit without it."
        for name in ("--no-verify", "--no-gpg-sign")
        if commit.has(name)
    ]
    for config in configs:
        key, equals, value = config.partition("=")
        if key.lower() == "core.hookspath":
            problems.append("`-c core.hooksPath` skips the git hooks. Commit without it.")
        if key.lower() == "commit.gpgsign" and equals and value.lower() in FALSE:
            problems.append("`-c commit.gpgsign=false` skips the signature. Commit without it.")
    return problems


def missing(commit: Commit, text: str | None, path: str) -> list[str]:
    """Returns the options that the required sign-off and signature need."""
    options = []
    if os.environ.get("GUARDRAILS_COMMIT_SIGNOFF", "").lower() != "off":
        signed = "\n".join([text or "", *trailers(commit)])
        if not commit.has("--signoff") and commit_msg.check_signoff(signed):
            options.append("-s")
    if os.environ.get("GUARDRAILS_COMMIT_SIGNATURE", "").lower() != "off":
        signs = _hook.git_output(path, "config", "--bool", "commit.gpgsign") == "true"
        if not commit.has("--gpg-sign") and not signs:
            options.append("-S")
    return options


def judge(call: _hook.Call) -> _hook.Verdict:
    verdict = _hook.Verdict()
    parsed = _command.parse(call.command)
    for position, command in enumerate(parsed.commands):
        git = _command.git_call(command)
        if git is None or git.subcommand != "commit":
            continue
        commit = read_commit(git.args)
        if commit.has("--dry-run"):
            continue
        path = _command.directory(call.cwd, parsed.commands, position, git)
        verdict.reasons.extend(bypasses(commit, git.configs))
        text = message(commit, command, parsed.heredocs, path)
        verdict.reasons.extend(message_problems(commit, text))
        # A directory that the text does not name is most often the repository of the call.
        options = missing(commit, text, path or call.cwd)
        if options:
            added = " ".join(options)
            verdict.reasons.append(
                f"the commit needs {added}. Run the same call with `git commit {added}` "
                "and the other options unchanged."
            )
    return verdict


def main() -> int:
    return _hook.run("commit guard", judge)


if __name__ == "__main__":
    sys.exit(main())
