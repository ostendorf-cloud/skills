# SPDX-License-Identifier: Apache-2.0
"""Reads the text of a shell command into simple commands.

It follows no variables, aliases, scripts or substitutions. It reads the string of
`sh -c`, `bash -c`, `zsh -c` and `eval` the same way as the text around it.
"""

from __future__ import annotations

import os
import re
import shlex
from dataclasses import dataclass, field

PUNCTUATION = ";&|()<>\n"
MAX_DEPTH = 5

ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
HEREDOC = re.compile(r"<<(-?)[ \t]*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\?([A-Za-z_][\w.-]*))")
HEREDOC_WORD = re.compile(r"__heredoc(\d+)__")

SHELLS = ("sh", "bash", "zsh")
KEYWORDS = ("if", "then", "else", "elif", "while", "until", "do", "!", "{", "}")

# A wrapper runs the command after it. The options listed here take a value.
WRAPPERS: dict[str, tuple[str, ...]] = {
    "env": ("-u", "--unset", "-C", "--chdir"),
    "sudo": ("-u", "-g", "-C", "-p", "-h", "-r", "-t", "-U", "--user", "--group"),
    "time": ("-o", "-f"),
    "command": (),
    "nohup": (),
    "timeout": ("-s", "--signal", "-k", "--kill-after"),
}

GIT_VALUE_OPTIONS = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env")


@dataclass
class Command:
    """One simple command."""

    # The words from the program on. The program is its base name.
    words: list[str]
    # Assignments and wrappers in front of the program.
    prefix: list[str] = field(default_factory=list)
    # Each redirection as operator and target.
    redirects: list[tuple[str, str]] = field(default_factory=list)
    # True for a command inside `sh -c` or `eval`.
    nested: bool = False

    @property
    def program(self) -> str:
        return self.words[0] if self.words else ""


@dataclass
class Parsed:
    commands: list[Command]
    # The bodies of the heredocs, in the order of the placeholders __heredocN__.
    heredocs: list[str]
    # False when the text cannot be split, for example after an open quote.
    complete: bool = True


@dataclass
class Git:
    """A call of git, split into the global options and the subcommand."""

    subcommand: str
    args: list[str]
    directories: list[str]
    configs: list[str]


def lift_heredocs(text: str, bodies: list[str]) -> str:
    """Moves heredoc bodies into `bodies` and drops comments and line continuations."""
    out: list[str] = []
    # Each frame is the kind of quoting and the depth of parentheses inside it.
    stack: list[list[object]] = [["plain", 0]]
    pending: list[tuple[str, bool]] = []
    index = 0
    while index < len(text):
        char = text[index]
        frame = stack[-1]
        kind = frame[0]
        if kind == "single":
            out.append(char)
            if char == "'":
                stack.pop()
            index += 1
            continue
        if char == "\\":
            if text[index + 1 : index + 2] != "\n":
                out.append(text[index : index + 2])
            index += 2
            continue
        if text.startswith("$(", index):
            out.append("$(")
            stack.append(["plain", 0])
            index += 2
            continue
        if kind == "double":
            out.append(char)
            if char == '"':
                stack.pop()
            index += 1
            continue
        if char in "'\"":
            stack.append(["single" if char == "'" else "double", 0])
        elif char == "(":
            frame[1] = int(str(frame[1])) + 1
        elif char == ")":
            if int(str(frame[1])) > 0:
                frame[1] = int(str(frame[1])) - 1
            elif len(stack) > 1:
                stack.pop()
        elif char == "#" and (index == 0 or text[index - 1] in " \t\n;&|("):
            end = text.find("\n", index)
            index = len(text) if end < 0 else end
            continue
        elif text.startswith("<<<", index):
            out.append("<<<")
            index += 3
            continue
        elif char == "<":
            found = HEREDOC.match(text, index)
            if found:
                word = found.group(2) or found.group(3) or found.group(4)
                out.append(f"<< __heredoc{len(bodies) + len(pending)}__")
                pending.append((word, found.group(1) == "-"))
                index = found.end()
                continue
        elif char == "\n" and pending:
            out.append(char)
            index += 1
            for word, strip_tabs in pending:
                lines = []
                while index < len(text):
                    end = text.find("\n", index)
                    end = len(text) if end < 0 else end
                    line = text[index:end]
                    index = end + 1
                    if strip_tabs:
                        line = line.lstrip("\t")
                    if line == word:
                        break
                    lines.append(line)
                bodies.append("\n".join(lines))
            pending = []
            continue
        out.append(char)
        index += 1
    bodies.extend("" for _ in pending)
    return "".join(out)


def tokens(text: str) -> list[str]:
    lexer = shlex.shlex(text, posix=True, punctuation_chars=PUNCTUATION)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    return list(lexer)


def simple_commands(words: list[str]) -> list[Command]:
    """Splits tokens at control operators and takes the redirections out."""
    commands: list[Command] = []
    current = Command([])
    index = 0
    while index < len(words):
        word = words[index]
        index += 1
        if word and all(char in PUNCTUATION for char in word):
            if ("<" in word or ">" in word) and not any(char in "()\n;|" for char in word):
                if current.words and current.words[-1].isdigit():
                    word = current.words.pop() + word
                target = words[index] if index < len(words) else ""
                current.redirects.append((word, target))
                index += 1
                continue
            if current.words or current.redirects:
                commands.append(current)
            current = Command([])
            continue
        current.words.append(word)
    if current.words or current.redirects:
        commands.append(current)
    return commands


def strip_prefix(command: Command) -> None:
    """Moves keywords, assignments and wrappers from the words into the prefix."""
    words = command.words
    index = 0
    while index < len(words):
        word = words[index]
        name = os.path.basename(word)
        if word in KEYWORDS or ASSIGNMENT.match(word):
            index += 1
            continue
        if name not in WRAPPERS:
            break
        end = index + 1
        while end < len(words) and (words[end].startswith("-") or ASSIGNMENT.match(words[end])):
            end += 2 if words[end] in WRAPPERS[name] else 1
        if name == "timeout":
            end += 1
        # A wrapper with nothing to run is the program itself, such as `env`.
        if end >= len(words) or (name == "command" and words[index + 1] in ("-v", "-V")):
            break
        index = end
    command.prefix = words[:index]
    command.words = words[index:]
    if command.words:
        command.words[0] = os.path.basename(command.words[0]) or command.words[0]


def inner_script(command: Command) -> str | None:
    """Returns the script of `sh -c` or `eval`."""
    if command.program == "eval":
        return " ".join(command.words[1:])
    if command.program not in SHELLS:
        return None
    args = command.words[1:]
    for index, word in enumerate(args):
        if not word.startswith("-"):
            return None
        if not word.startswith("--") and "c" in word:
            rest = [value for value in args[index + 1 :] if not value.startswith("-")]
            return rest[0] if rest else None
    return None


def parse(text: str, depth: int = 0, bodies: list[str] | None = None) -> Parsed:
    bodies = [] if bodies is None else bodies
    lifted = lift_heredocs(text, bodies)
    try:
        found = simple_commands(tokens(lifted))
    except ValueError:
        return Parsed([], bodies, complete=False)
    parsed = Parsed([], bodies)
    for command in found:
        strip_prefix(command)
        script = inner_script(command) if depth < MAX_DEPTH else None
        if script is None:
            command.nested = depth > 0
            parsed.commands.append(command)
            continue
        inner = parse(script, depth + 1, bodies)
        parsed.complete = parsed.complete and inner.complete
        parsed.commands.extend(inner.commands)
    return parsed


def git_call(command: Command) -> Git | None:
    if command.program != "git":
        return None
    words = command.words
    directories: list[str] = []
    configs: list[str] = []
    index = 1
    while index < len(words) and words[index].startswith("-"):
        option = words[index]
        if option in GIT_VALUE_OPTIONS:
            value = words[index + 1] if index + 1 < len(words) else ""
            if option == "-C":
                directories.append(value)
            if option == "-c":
                configs.append(value)
            index += 2
            continue
        index += 1
    if index >= len(words):
        return None
    return Git(words[index], words[index + 1 :], directories, configs)


def directory(cwd: str, commands: list[Command], position: int, git: Git) -> str:
    """Returns the directory of a git call, after the `cd` before it and its `-C`."""
    path = cwd
    for command in commands[:position]:
        if command.program == "cd" and len(command.words) > 1:
            path = os.path.join(path, os.path.expanduser(command.words[-1]))
    for part in git.directories:
        path = os.path.join(path, os.path.expanduser(part))
    return path


def quote(words: list[str]) -> str:
    """Returns words as a command line that a person can copy."""
    return " ".join(shlex.quote(word) for word in words)
