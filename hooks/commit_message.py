#!/usr/bin/env python3
# Copyright 2026 Simon Ostendorf
# SPDX-License-Identifier: Apache-2.0
"""PreToolUse hook on Bash. Denies a `git commit` whose subject is not a Conventional
Commit, whose subject exceeds 72 characters, or whose message carries an attribution
trailer, a generated-by marker at the start of a line, or a link to Claude or
Anthropic outside the allowed documentation hosts.
"""

import os
import re
import sys
from typing import Optional

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _common  # noqa: E402

EVENT = "PreToolUse"

HEADER = re.compile(
    r"^(feat|fix|chore|docs|style|refactor|perf|test|build|ci|revert)"
    r"(\([a-z0-9._/-]+\))?!?: .+$"
)
SUBJECT_LIMIT = 72

MESSAGE_SOURCE = re.compile(r"(?:^|\s)(-[A-Za-z]*m\b|--message\b|-F\b|--file\b)")

TRAILER = re.compile(r"co-authored-by:", re.IGNORECASE)
GENERATED_WITH = re.compile(r"(?m:^[^\w\n]*Generated with\b)")
DOMAIN_LINK = re.compile(r"(?i)\b((?:[a-z0-9-]+\.)*(?:claude\.com|claude\.ai|anthropic\.com))\b")
ALLOWED_DOC_HOSTS = {
    "docs.claude.com",
    "code.claude.com",
    "platform.claude.com",
    "docs.anthropic.com",
}

HEREDOC_MESSAGE = re.compile(r"<<[-~]?['\"]?(\w+)['\"]?\s*\n(.*?)\n\1", re.DOTALL)
# A `$(cat <<'EOF' ... EOF)` command substitution: the shell turns it into the value of
# the -m flag it sits in.
HEREDOC_SUBSTITUTION = re.compile(
    r"\$\(\s*cat\s+<<[-~]?['\"]?(\w+)['\"]?\s*\n(.*?)\n\1\s*\)", re.DOTALL
)
PLACEHOLDER = "\x00heredoc{}\x00"
PLACEHOLDER_PATTERN = re.compile(r"\x00heredoc(\d+)\x00")
MESSAGE_FLAG = re.compile(r"(?:^|\s)(?:-[A-Za-z]*m|--message=?)\s*(['\"])(.*?)(?<!\\)\1", re.DOTALL)
MESSAGE_FLAG_BARE = re.compile(r"(?:^|\s)-[A-Za-z]*m\s+([^\s'\"]+)")
FILE_FLAG = re.compile(r"(?:^|\s)(?:-F|--file)(?:\s+|=)(\S+)")

FORMAT_HINT = (
    "Use type(scope)!: subject, with type one of feat, fix, chore, docs, style, "
    "refactor, perf, test, build, ci, revert, at most 72 characters. This applies "
    "inside a repository, not in a fixture under the session scratch directory."
)


def mask_heredoc_substitutions(text: str) -> tuple[str, list[str]]:
    """text with every `$(cat <<'EOF' ... EOF)` replaced by a placeholder, and the
    bodies of those heredocs in order.

    A body may hold quotes or a `-m` of its own, so it stays out of the flag parsing
    until the values are read.
    """
    bodies: list[str] = []

    def replace(match: "re.Match[str]") -> str:
        bodies.append(match.group(2))
        return PLACEHOLDER.format(len(bodies) - 1)

    return HEREDOC_SUBSTITUTION.sub(replace, text), bodies


def extract_messages(command: str) -> list[str]:
    """Every -m/--message value in command, in the order they appear.

    A heredoc command substitution inside a value is expanded to its body, so it is
    one value among the others and not the whole message.
    """
    masked, bodies = mask_heredoc_substitutions(command)
    matches: list[tuple[int, str]] = []
    for match in MESSAGE_FLAG.finditer(masked):
        matches.append((match.start(), match.group(2)))
    for match in MESSAGE_FLAG_BARE.finditer(masked):
        matches.append((match.start(), match.group(1)))
    matches.sort(key=lambda item: item[0])

    def unmask(hit: "re.Match[str]") -> str:
        # The command text may hold a placeholder of its own. Only an index the masking
        # handed out is a heredoc, any other match stays as written.
        index = int(hit.group(1))
        return bodies[index] if index < len(bodies) else hit.group(0)

    return [PLACEHOLDER_PATTERN.sub(unmask, value) for _, value in matches]


def extract_message(
    command: str,
    cwd: Optional[str],
    segment: Optional[str] = None,
    offset: Optional[int] = None,
) -> Optional[str]:
    """The commit message the command would write, or None when it carries none.

    Only the `git commit` segment is read, so a -m of another part of a chained command
    is ignored. A heredoc body sits on the lines after its segment, so it is searched in
    the command from the segment on. A heredoc inside a -m value is not that: it is one
    value of the flag and is read with the other values. Every -m/--message value of the
    segment is concatenated in order: the first is the subject, the rest become the
    body, the same way git itself joins multiple -m flags. The caller passes the offset
    of the segment in the command, so a repeated identical segment reads its own heredoc
    and not the first one.
    """
    if segment is None:
        segment = command
    start = command.find(segment) if offset is None else offset
    if "<<" in mask_heredoc_substitutions(segment)[0] and start >= 0:
        # Search the masked command, so a heredoc inside a -m value is not taken for the
        # message. The offset is the masked length of the text before the segment.
        masked_command = mask_heredoc_substitutions(command)[0]
        masked_start = len(mask_heredoc_substitutions(command[:start])[0])
        heredoc = HEREDOC_MESSAGE.search(masked_command, masked_start)
        if heredoc:
            return heredoc.group(2)

    file_match = FILE_FLAG.search(mask_heredoc_substitutions(segment)[0])
    if file_match:
        file_path = file_match.group(1).strip("'\"")
        if file_path == "-":
            return None
        path = file_path if os.path.isabs(file_path) else os.path.join(cwd or "", file_path)
        try:
            with open(path, encoding="utf-8") as handle:
                return handle.read()
        except OSError:
            return None

    values = extract_messages(segment)
    if not values:
        return None
    return "\n\n".join(values)


def carries_forbidden_text(text: str) -> bool:
    """Whether text holds an attribution trailer, a generated-by marker at the start
    of a line, or a Claude or Anthropic link outside the allowed documentation hosts.

    Matches run on the text with its fenced blocks and inline code spans stripped, so
    a quotation of the pattern inside a span or a fence is not denied.
    """
    text = _common.strip_code(text)
    if TRAILER.search(text):
        return True
    if GENERATED_WITH.search(text):
        return True
    for match in DOMAIN_LINK.finditer(text):
        if match.group(1).lower() not in ALLOWED_DOC_HOSTS:
            return True
    return False


def message_violation(message: str) -> Optional[str]:
    """The deny reason for a commit message, or None when it is fine."""
    lines = message.strip("\n").splitlines()
    if not lines:
        return None

    subject = lines[0]

    if len(subject) > SUBJECT_LIMIT or not HEADER.match(subject):
        return f"Commit subject {subject!r} is not a Conventional Commit. {FORMAT_HINT}"

    if carries_forbidden_text(message):
        return (
            "Commit message carries an attribution line, a generated-by marker or a link "
            "to Claude or Anthropic. The baseline forbids attribution lines, session links "
            "or tool names in commits, pull requests and comments. This applies inside a "
            "repository."
        )

    return None


def main() -> int:
    payload = _common.read_payload()
    command = (payload.get("tool_input") or {}).get("command") or ""
    cwd = payload.get("cwd") or os.getcwd()

    # Every `git commit` segment is judged on its own message. A part that is not a
    # commit, such as `git tag -m` or `echo -m`, is ignored.
    cursor = 0
    for raw_part, directory in _common.part_dirs(command, cwd):
        # Parts come in command order, so searching from the end of the previous part
        # finds this part's own position even when an identical part came before.
        offset = command.find(raw_part, cursor)
        if offset >= 0:
            cursor = offset + len(raw_part)
        part = _common.normalize_command_part(raw_part)
        normalized, path = _common.strip_global_git_options(part)
        if not (normalized.startswith("git commit") or normalized == "git commit"):
            continue

        # A commit in a throwaway fixture repository under the session scratch directory
        # or $TMPDIR is outside this check. A commit in a real repository is checked.
        if _common.in_scratch(_common.git_part_dir(raw_part, directory, path)):
            continue

        if "--amend" in raw_part and not MESSAGE_SOURCE.search(raw_part):
            continue

        message = extract_message(command, path or cwd, raw_part, offset)
        if message is None:
            continue

        reason = message_violation(message)
        if reason:
            return _common.deny(EVENT, reason)

    return _common.emit_empty()


if __name__ == "__main__":
    sys.exit(_common.run_main(main))
