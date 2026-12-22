# SPDX-License-Identifier: Apache-2.0
"""Denies a push to the default branch and every `git push` that does not stand alone.

Claude Code runs `git push` outside the sandbox only as a command of its own, so this
one rule replaces reading every way to wrap it.
"""

from __future__ import annotations

import fnmatch
import os
import re
import sys

import _command
import _hook

ALONE = "`git push` has to be the only command of its call"
MENTIONS = (re.compile(r"\bgit\b"), re.compile(r"\bpush\b"))

# The long options that are denied, each with the shortest form that is matched.
DENIED = {
    "--all": "--al",
    "--branches": "--br",
    "--mirror": "--mir",
    "--no-verify": "--no-veri",
    "--force": "--forc",
    # Both name a program for git to run.
    "--receive-pack": "--rece",
    "--exec": "--e",
}
VALUE_OPTIONS = ("-o", "--push-option", "--repo", "--receive-pack", "--exec")
ALWAYS_DEFAULT = ("main", "master")


def denied_option(word: str) -> str | None:
    """Returns the denied option that a word stands for."""
    if word.startswith("--"):
        name = word.split("=", 1)[0]
        for option, shortest in DENIED.items():
            if name.startswith(shortest) and option.startswith(name):
                return option
        return None
    if word.startswith("-"):
        for char in word[1:]:
            if char == "o":
                return None
            if char == "f":
                return "-f"
    return None


def split_args(args: list[str]) -> tuple[list[str], list[str], str]:
    """Returns the options, the positional words and the value of --repo."""
    options: list[str] = []
    positional: list[str] = []
    repo = ""
    index = 0
    while index < len(args):
        word = args[index]
        index += 1
        if word == "--":
            positional.extend(args[index:])
            break
        if not word.startswith("-"):
            positional.append(word)
            continue
        options.append(word)
        if word.startswith("--repo="):
            repo = word.split("=", 1)[1]
        if word in VALUE_OPTIONS:
            if word == "--repo" and index < len(args):
                repo = args[index]
            index += 1
    return options, positional, repo


def current_branch(path: str) -> str:
    return _hook.git_output(path, "symbolic-ref", "--quiet", "--short", "HEAD") or ""


def push_targets(path: str, branch: str) -> list[str]:
    """Returns the branches that a bare push or `HEAD` writes to."""
    ref = _hook.git_output(path, "rev-parse", "--abbrev-ref", "@{push}")
    if not ref:
        return [branch]
    for remote in (_hook.git_output(path, "remote") or "").split():
        if ref.startswith(remote + "/"):
            return [ref[len(remote) + 1 :]]
    return [ref]


def default_branches(path: str, remote: str) -> set[str]:
    names = set(ALWAYS_DEFAULT)
    ref = _hook.git_output(path, "symbolic-ref", "--quiet", f"refs/remotes/{remote}/HEAD")
    if ref:
        names.add(ref.removeprefix(f"refs/remotes/{remote}/"))
    return names


def push_remote(path: str, branch: str) -> str:
    for key in (f"branch.{branch}.pushRemote", "remote.pushDefault", f"branch.{branch}.remote"):
        value = _hook.git_output(path, "config", "--get", key)
        if value:
            return value
    return "origin"


def target_problems(git: _command.Git, path: str) -> list[str]:
    options, positional, repo = split_args(git.args)
    problems = []
    for word in options:
        option = denied_option(word)
        if option in ("-f", "--force"):
            problems.append(
                f"{option} is denied. On a feature branch use `git push --force-with-lease`."
            )
        elif option in ("--receive-pack", "--exec"):
            problems.append(f"{option} is denied, because it names a program to run. Leave it out.")
        elif option:
            problems.append(f"{option} is denied. Push one branch: `git push origin HEAD`.")
    # The shell expands braces into several words. `@{…}` is a name of git.
    braces = any(
        re.search(r"[{}]", re.sub(r"@\{[^{},]*\}", "", word)) for word in options + positional
    )
    if braces or any("$" in word or "`" in word for word in positional):
        problems.append("Write the branch name out, or use HEAD.")
        return problems

    branch = current_branch(path)
    specs = positional if repo else positional[1:]
    remote = repo or (positional[0] if positional else push_remote(path, branch))
    defaults = default_branches(path, remote)
    deletes = any(word == "--delete" or re.match(r"^-[a-z]*d", word) for word in options)

    targets: list[str] = []
    tag = False
    for spec in specs:
        if tag or spec == "tag":
            tag = not tag
            continue
        if spec.startswith("+"):
            problems.append(
                "`+<ref>` forces the push and is denied. On a feature branch use "
                "`git push --force-with-lease`."
            )
            spec = spec[1:]
        if spec == ":":
            problems.append("`:` pushes every matching branch. Name one branch.")
            continue
        source, colon, target = spec.partition(":")
        target = target if colon else source
        if target in ("HEAD", "@") and not deletes:
            targets.extend(push_targets(path, branch))
        else:
            targets.append(target)
    if not specs and not any(word in ("--tags", "--delete") for word in options):
        targets.extend(push_targets(path, branch))

    for target in targets:
        name = target.removeprefix("refs/").removeprefix("heads/")
        hit = sorted(value for value in defaults if fnmatch.fnmatchcase(value, name))
        if hit:
            problems.append(
                f"{hit[0]} is the default branch and takes no push. Create a branch with "
                "`git switch -c <type>/<topic>`, push it with `git push -u origin HEAD` and "
                "open a pull request."
            )
    return problems


def alone(parsed: _command.Parsed, text: str) -> bool:
    if len(parsed.commands) != 1:
        return False
    command = parsed.commands[0]
    return (
        not command.prefix
        and not command.nested
        and all(found == ("2>&", "1") for found in command.redirects)
        and re.match(r"git push(\s|$)", text.strip()) is not None
    )


def judge(call: _hook.Call) -> _hook.Verdict:
    verdict = _hook.Verdict()
    parsed = _command.parse(call.command)
    if not parsed.complete:
        if all(pattern.search(call.command) for pattern in MENTIONS):
            verdict.reasons.append(
                f"the command cannot be read, and {ALONE}. Run `git push -u origin HEAD` alone."
            )
        return verdict
    for position, command in enumerate(parsed.commands):
        git = _command.git_call(command)
        if git is None or git.subcommand != "push":
            continue
        path = _command.directory(call.cwd, parsed.commands, position, git)
        problems = target_problems(git, path or call.cwd)
        verdict.reasons.extend(problems)
        if alone(parsed, call.command):
            continue
        if problems:
            verdict.reasons.append(f"Also, {ALONE}.")
            continue
        push = _command.quote(["git", "push", *git.args])
        way = f"Run exactly this as its own call: `{push}`."
        if path is None:
            way = (
                "Run `cd <path>` as its own call, with the path written out, then exactly "
                f"`{push}`."
            )
        elif path != os.path.normpath(call.cwd):
            way = f"Run `cd {_command.quote([path])}` as its own call, then exactly `{push}`."
        verdict.reasons.append(
            f"{ALONE}, from the directory of the repository, without a chain, pipe, `cd`, "
            f"`git -C`, `git -c` or assignment. {way} Run the other commands in a separate call."
        )
    return verdict


def main() -> int:
    return _hook.run("push guard", judge)


if __name__ == "__main__":
    sys.exit(main())
