# SPDX-License-Identifier: Apache-2.0
"""Denies a call that prints a secret, reads a secret file or commits a secret.

No message holds the value of a secret.
"""

from __future__ import annotations

import fnmatch
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import _command
import _hook
import commit_guard

# The programs and the words, without flags, that print a secret.
STORE = (("read",), ("kv", "get"), ("print", "token"))
STATE = (("output",), ("show",), ("console",), ("state", "show"), ("state", "pull"))
PRINTS: dict[str, tuple[tuple[str, ...], ...]] = {
    "bao": STORE,
    "vault": STORE,
    "tofu": STATE,
    "terraform": STATE,
    "gh": (("auth", "token"), ("auth", "git-credential", "get")),
    "bws": (("secret", "get"), ("secret", "list")),
    "bw": (("get",),),
    "op": (("read",), ("item", "get")),
    "pass": (("show",),),
    "sops": (("decrypt",),),
    "aws": (("secretsmanager", "get-secret-value"),),
    "gcloud": (("secrets", "versions", "access"),),
    "az": (("keyvault", "secret", "show"),),
}
KUBECTL_VALUES = (
    "-n",
    "--namespace",
    "--context",
    "--cluster",
    "--kubeconfig",
    "-l",
    "--selector",
    "--field-selector",
    "--user",
    "-s",
    "--server",
)

READERS = ("cat", "head", "tail", "less", "base64")
EXAMPLES = (".env.example", ".env.sample", ".env.template", ".env.dist")
SECRET_NAMES = (
    ".env",
    ".env.*",
    ".netrc",
    "id_rsa",
    "id_ecdsa",
    "id_ed25519",
    "kubeconfig",
    "talosconfig",
    "*.key",
    "*private-key*.pem",
    "*.tfstate",
    "*.tfstate.*",
    "secrets*.tfvars*",
)
SECRET_FOLDERS = ("~/.ssh", "~/.gnupg")
# A file of these names is secret only with a key inside, so a CA bundle stays readable.
BY_CONTENT = ("*.pem",)
KEY_MARK = b"PRIVATE KEY"

SECRET_PARTS = {"TOKEN", "SECRET", "PASSWORD", "KEY"}
# ${#NAME} is the length and ${NAME:+text} says only that the variable is set.
VARIABLE = re.compile(r"\$(?:\{!?([A-Za-z_]\w*)(?!\w|:?\+)|([A-Za-z_]\w*))")

PATTERNS = {
    "private key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY(?: BLOCK)?-----"),
    "key ID of AWS": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "GitHub token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_\w{22,})"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}"),
}
HUNK = re.compile(r"^@@ -\S+ \+(\d+)")
STAGING = ("add", "rm", "mv", "stage")
LEAKS_FOUND = 3


def secret_variable(name: str) -> bool:
    return bool(SECRET_PARTS.intersection(name.upper().split("_")))


def secret_name(name: str) -> bool:
    if name in EXAMPLES:
        return False
    return any(fnmatch.fnmatchcase(name, pattern) for pattern in SECRET_NAMES)


def secret_path(path: str, cwd: str) -> bool:
    """True for a path that holds a secret, through every symlink."""
    written = os.path.normpath(os.path.join(cwd, os.path.expanduser(path)))
    real = os.path.realpath(written)
    for candidate in (written, real):
        if secret_name(os.path.basename(candidate)):
            return True
        for folder in SECRET_FOLDERS:
            if (candidate + "/").startswith(os.path.expanduser(folder) + "/"):
                return True
    if any(fnmatch.fnmatchcase(os.path.basename(real), pattern) for pattern in BY_CONTENT):
        try:
            return KEY_MARK in Path(real).read_bytes()
        except (FileNotFoundError, IsADirectoryError):
            return False
    return False


def runs(args: list[str], wanted: tuple[str, ...]) -> bool:
    """True when the subcommand of `args` starts with the wanted words.

    No list says which options take a value, so the word after an option without `=` is read
    both ways: as its value and as a word of the subcommand.
    """
    matched = {0}
    optional = False
    for word in args:
        if word.startswith("-"):
            optional = "=" not in word
            continue
        advanced = {count + 1 for count in matched if wanted[count] == word}
        matched = advanced | matched if optional else advanced
        if len(wanted) in matched:
            return True
        optional = False
    return False


def env_prints(args: list[str]) -> bool:
    """True for `env` with no command to run."""
    skip = False
    for word in args:
        if skip:
            skip = False
        elif word.startswith("-"):
            skip = word in ("-u", "--unset", "-C", "--chdir")
        elif "=" not in word:
            return False
    return True


def kubectl_raw(args: list[str]) -> bool:
    """True when `--raw` asks the server for secrets."""
    return any(word.split("=")[0] == "--raw" for word in args) and any(
        re.search(r"/secrets(/|\?|$)", word) for word in args
    )


def kubectl_prints(args: list[str]) -> bool:
    words: list[str] = []
    output = ""
    index = 0
    while index < len(args):
        word = args[index]
        index += 1
        following = args[index] if index < len(args) else ""
        if word in ("-o", "--output"):
            output = following
            index += 1
        elif word.startswith(("-o", "--output=")):
            output = word.split("=", 1)[1] if "=" in word else word[2:]
        elif word.startswith("--template"):
            output = "go-template"
        elif word in KUBECTL_VALUES:
            index += 1
        elif not word.startswith("-"):
            words.append(word)
    if "get" not in words or output in ("", "name", "wide"):
        return False
    return any(
        kind.split("/")[0].split(".")[0] in ("secret", "secrets")
        for word in words[words.index("get") + 1 :]
        for kind in word.split(",")
    )


def prints_secret(command: _command.Command) -> str | None:
    """Returns why a command prints a secret, with the way that works."""
    program, args = command.program, command.words[1:]
    plain = [word for word in args if not word.startswith("-")]
    printed = f"`{program}` prints a secret here, which is denied."
    hand = "Pass the secret to the program that needs it without printing it, or ask the person."
    if program == "kubectl" and (kubectl_prints(args) or kubectl_raw(args)):
        return f"{printed} `kubectl get secret -o name` lists the secrets."
    if any(runs(args, wanted) for wanted in PRINTS.get(program, ())):
        return f"{printed} {hand}"
    flags = (
        (
            program == "gh"
            and runs(args, ("auth", "status"))
            and bool({"--show-token", "-t"} & set(args))
        )
        or (program == "sops" and bool({"-d", "--decrypt"} & set(args)))
        or (program == "security" and runs(args, ("find-generic-password",)) and "-w" in args)
    )
    if flags:
        return f"{printed} {hand}"
    if program == "export" and args == ["-p"]:
        return "`export -p` prints every variable, secrets included. Use `printenv NAME` for one."
    if program == "env" and env_prints(args):
        return "`env` prints every variable, secrets included. Use `printenv NAME` for one."
    if program == "printenv" and not plain:
        return "`printenv` prints every variable, secrets included. Use `printenv NAME` for one."
    names = [word for word in plain if program == "printenv"]
    if program in ("echo", "printf"):
        names = [a or b for word in args for a, b in VARIABLE.findall(word)]
    for name in names:
        if secret_variable(name):
            return (
                f"{program} would print the secret variable {name}. "
                f'To see whether it is set, run `echo "${{{name}:+set}}"`.'
            )
    return None


def reads_secret(parsed: _command.Parsed, position: int, cwd: str) -> str | None:
    command = parsed.commands[position]
    paths = [target for operator, target in command.redirects if operator == "<"]
    if command.program in READERS:
        paths += [word for word in command.words[1:] if not word.startswith("-")]
    folder = _command.working_directory(cwd, parsed.commands, position)
    for path in paths:
        if _command.HEREDOC_WORD.fullmatch(path):
            continue
        if secret_path(path, folder or cwd):
            return secret_file(path)
        by_content = any(fnmatch.fnmatchcase(os.path.basename(path), p) for p in BY_CONTENT)
        if folder is None and by_content and not os.path.isabs(os.path.expanduser(path)):
            return (
                f"{path} cannot be checked for a private key, because the directory of the "
                "command is unknown. Give the whole path of the file."
            )
    return None


def secret_file(path: str) -> str:
    return (
        f"{path} is a secret file and stays closed. Work from an example file such as "
        ".env.example, or ask the person."
    )


def stages_itself(
    parsed: _command.Parsed, position: int, commit: commit_guard.Commit, cwd: str
) -> str | None:
    """Returns why the staged files are unknown before the call runs."""
    # Each staging command with the directory it has to run in.
    steps: list[tuple[str | None, str]] = []
    for index, command in enumerate(parsed.commands[:position]):
        git = _command.git_call(command)
        if git is not None and git.subcommand in STAGING:
            folder = _command.working_directory(cwd, parsed.commands, index)
            steps.append((folder, _command.quote(command.words)))
    commit_git = _command.git_call(parsed.commands[position])
    if commit_git is None:
        return None
    folder = _command.directory(cwd, parsed.commands, position, commit_git)
    if commit.has("--all"):
        steps.append((folder, "git add -u"))
    if commit.paths:
        steps.append((folder, _command.quote(["git", "add", "--", *commit.paths])))
    picks = ("--patch", "--interactive", "--include", "--only", "--pathspec-from-file")
    if any(commit.has(name) for name in picks) and not steps:
        steps.append((folder, "git add <paths>"))
    if not steps:
        return None
    calls = []
    current: str | None = os.path.normpath(cwd)
    for place, call in steps:
        if place != current:
            calls.append("cd <path>" if place is None else _command.quote(["cd", place]))
            current = place
        calls.append(call)
    return (
        "stage first, then commit in a second call, so the staged files can be scanned. "
        f"Call 1: `{' && '.join(calls)}`. Call 2: the same `git commit` without the staging "
        "command, `-a` and paths."
    )


def added_lines(diff: str) -> list[tuple[str, int, str]]:
    """Returns file, line number and text of every line that a diff adds."""
    lines = []
    file, number, header = "", 0, True
    for line in diff.split("\n"):
        hunk = HUNK.match(line)
        if line.startswith("diff --git "):
            header = True
        elif hunk:
            number, header = int(hunk.group(1)), False
        elif header and line.startswith("+++ "):
            file = line[4:].rstrip("\t").removeprefix("b/")
        elif not header and line.startswith("+"):
            lines.append((file, number, line[1:]))
            number += 1
    return lines


def staged_lines(path: str) -> list[tuple[str, int, str]]:
    """Returns the lines that the staged changes add, without running a program for them."""
    diff = _hook.git_output(
        path, "-c", "core.quotePath=false", "diff", "--cached", "--unified=0",
        "--no-color", "--no-ext-diff", "--no-textconv", "--submodule=short",
        "--src-prefix=a/", "--dst-prefix=b/",
    )  # fmt: skip
    if diff is None:
        raise RuntimeError(
            "git cannot show the staged changes. In a partial clone, run `git diff --cached` in "
            "your own terminal first, so that the missing objects are fetched."
        )
    return added_lines(diff)


def scan_patterns(lines: list[tuple[str, int, str]]) -> list[str]:
    return [
        f"{file}:{number} holds a {kind}"
        for file, number, text in lines
        for kind, pattern in PATTERNS.items()
        if pattern.search(text)
    ]


def scan_gitleaks(path: str, lines: list[tuple[str, int, str]]) -> list[str] | None:
    """Returns the findings of gitleaks, or None when it cannot run.

    gitleaks reads the added lines from stdin, so the hook alone reads the repository.
    """
    with tempfile.TemporaryDirectory() as folder:
        report = Path(folder) / "report.json"
        try:
            result = subprocess.run(
                [
                    "gitleaks",
                    "stdin",
                    "--redact",
                    "--no-banner",
                    "--exit-code",
                    str(LEAKS_FOUND),
                    "--report-format",
                    "json",
                    "--report-path",
                    str(report),
                ],
                cwd=path,
                input="".join(f"{text}\n" for _, _, text in lines).encode(),
                capture_output=True,
                timeout=12,
                check=False,
            )
            if result.returncode == 0:
                return []
            if result.returncode != LEAKS_FOUND:
                return None
            findings = []
            for found in json.loads(report.read_text(encoding="utf-8")):
                file, number, _ = lines[found["StartLine"] - 1]
                findings.append(f"{file}:{number} holds a secret ({found['RuleID']})")
            return findings
        except (OSError, subprocess.TimeoutExpired):
            return None


def scan_staged(path: str | None, verdict: _hook.Verdict) -> None:
    top = None if path is None else _hook.git_output(path, "rev-parse", "--show-toplevel")
    if top is None:
        verdict.reasons.append(
            "the repository of this commit cannot be found, so it cannot be scanned. Run "
            "`cd <path>` as its own call, with the path written out, then `git commit` alone "
            "without `-C`."
        )
        return
    names = _hook.git_output(top, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "-z")
    findings = []
    for name in filter(None, (names or "").split("\0")):
        base = os.path.basename(name)
        if any(fnmatch.fnmatchcase(base, pattern) for pattern in BY_CONTENT):
            content = _hook.git_output(top, "show", "--no-textconv", f":{name}") or ""
            if KEY_MARK.decode() in content:
                findings.append(f"{name} is a secret file")
        if secret_name(base):
            findings.append(f"{name} is a secret file")
    installed = any(
        os.access(os.path.join(folder, "gitleaks"), os.X_OK)
        for folder in os.environ.get("PATH", "").split(os.pathsep)
    )
    lines = staged_lines(top)
    leaks = scan_gitleaks(top, lines) if installed else None
    if leaks is None:
        if installed:
            verdict.notes.append("gitleaks cannot run, the staged changes got the patterns only")
        leaks = scan_patterns(lines)
    findings.extend(leaks)
    if findings:
        verdict.reasons.append(
            "the staged changes hold secrets: "
            + "; ".join(findings)
            + ". Take them out with `git restore --staged <file>` or remove the value, "
            "then commit again."
        )


def judge(call: _hook.Call) -> _hook.Verdict:
    verdict = _hook.Verdict()
    if call.tool not in ("Bash", "Monitor"):
        verdict.reasons.extend(
            secret_file(path) for path in call.paths if secret_path(path, call.cwd)
        )
        return verdict
    parsed = _command.parse(call.command)
    if not parsed.complete:
        if re.search(r"\bgit\b[^\n]*\bcommit\b", call.command):
            verdict.reasons.append(
                "the command cannot be read, so the commit cannot be scanned. "
                "Run `git commit` in a call of its own with plain quoting."
            )
        return verdict
    for position, command in enumerate(parsed.commands):
        for reason in (prints_secret(command), reads_secret(parsed, position, call.cwd)):
            if reason:
                verdict.reasons.append(reason)
        git = _command.git_call(command)
        if git is None or git.subcommand != "commit":
            continue
        commit = commit_guard.read_commit(git.args)
        if commit.has("--dry-run"):
            continue
        reason = stages_itself(parsed, position, commit, call.cwd)
        if reason:
            verdict.reasons.append(reason)
        else:
            scan_staged(_command.directory(call.cwd, parsed.commands, position, git), verdict)
    return verdict


def main() -> int:
    return _hook.run("secret guard", judge)


if __name__ == "__main__":
    sys.exit(main())
