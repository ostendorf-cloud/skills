# SPDX-License-Identifier: Apache-2.0
"""Writes the sandbox and the permissions of guardrails into one configuration folder.

Usage:
    python3 scripts/guardrails.py [--program claude|codex|antigravity|copilot] apply <folder>
    python3 scripts/guardrails.py [--program claude|codex|antigravity|copilot] check <folder>
    python3 scripts/guardrails.py [--program claude|codex|antigravity|copilot] remove <folder>

The default program is Claude Code. Its template plugins/guardrails/settings/claude.json is
the source of the rules for every program. The template of the program and
<folder>/guardrails.local.json add the values of the program.

`apply` shows the difference and asks. Claude Code gets <folder>/settings.json, Antigravity
<folder>/antigravity-cli/settings.json, GitHub Copilot CLI <folder>/settings.json, Codex
<folder>/config.toml and <folder>/rules/guardrails.rules. A config.toml with other settings
is never rewritten: the script prints the block to add. <folder>/guardrails.state.json
records what the script wrote, and `remove` takes back exactly that. `check` changes no
settings and says whether they are active. Copilot is untried: no live run has shown that it
applies the settings. A person runs the script: it refuses in a windkraft run, and `apply`
and `remove` need a terminal.

Exit codes: 0 done, nothing to do or active, 1 not written after the question or not active,
2 refused.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import difflib
import json
import os
import queue
import re
import shlex
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "plugins" / "guardrails" / "settings"
TEMPLATE = TEMPLATES / "claude.json"

SETTINGS = "settings.json"
CONFIG = "config.toml"
RULES = "rules/guardrails.rules"
LOCAL = "guardrails.local.json"
STATE = "guardrails.state.json"

PLUGIN = "guardrails@ostendorf-cloud-skills"
MARKETPLACE = "ostendorf-cloud/skills"
PLUGIN_URL = f"https://github.com/{MARKETPLACE}/tree/main/plugins/guardrails"
MINIMUM_CLAUDE = (2, 1, 345)
# The versions that the tests of this script run.
MINIMUM_CODEX = (0, 179, 0)
MINIMUM_ANTIGRAVITY = (1, 6, 1)
# The version whose documentation was read. No test has run Copilot.
MINIMUM_COPILOT = (1, 0, 129)
COPILOT_DENIED = "sandbox.userPolicy.filesystem.deniedPaths"
COPILOT_WRITABLE = "sandbox.userPolicy.filesystem.readwritePaths"
# Copilot keeps its updates and its plugin marketplaces there, on Linux and macOS. A command
# that can write there changes what a later session runs.
COPILOT_CACHES = ("~/.cache/copilot", "~/Library/Caches/copilot")
COPILOT_UNTRIED = (
    "Copilot is untried: before you rely on these settings, go through the check list for "
    "Copilot in docs/02.guides/5.guardrails.md."
)
CODEX_TIMEOUT = 30
# The decisions of a Codex rule.
DECISIONS = ("forbidden", "prompt")

# JSON data: its shape is that of the settings of Claude Code, which this script only merges.
Json = dict[str, object]
KeyPath = list[str]


class RefusedError(Exception):
    """The reason why the script does nothing."""


@dataclass
class State:
    """What `apply` changed, so that `remove` can take back exactly that."""

    had_file: bool = True
    program: str = "claude"
    # The text of config.toml of Codex that the script wrote.
    config: str | None = None
    # List entries the script added.
    added: list[Json] = field(default_factory=list)
    # Single values the script set, with the value before when there was one.
    replaced: list[Json] = field(default_factory=list)
    # Objects and lists the script created.
    created: list[KeyPath] = field(default_factory=list)


def detect_system(platform: str, proc_version: str) -> str:
    if platform == "darwin":
        return "macos"
    if platform.startswith("linux"):
        return "wsl2" if "microsoft" in proc_version.lower() else "linux"
    raise RefusedError("guardrails runs on macOS, Linux and WSL2, not on this system")


def merge(base: object, extra: object) -> object:
    """Objects merge, lists get the missing entries, single values are replaced."""
    if isinstance(base, dict) and isinstance(extra, dict):
        result = dict(base)
        for key, value in extra.items():
            result[key] = merge(result[key], value) if key in result else copy.deepcopy(value)
        return result
    if isinstance(base, list) and isinstance(extra, list):
        result_list = list(base)
        result_list.extend(copy.deepcopy(v) for v in extra if v not in result_list)
        return result_list
    return copy.deepcopy(extra)


def take_out(data: object, remove: object) -> object:
    """Returns data without the entries and values that `remove` names, in the same shape."""
    if isinstance(data, dict) and isinstance(remove, dict):
        return {
            k: take_out(v, remove[k]) if k in remove else v
            for k, v in data.items()
            if not (
                k in remove
                and not isinstance(v, (dict, list))
                and type(v) is type(remove[k])
                and v == remove[k]
            )
        }
    if isinstance(data, list) and isinstance(remove, list):
        return [value for value in data if value not in remove]
    return data


def substitute(data: object, values: dict[str, str]) -> object:
    if isinstance(data, dict):
        return {key: substitute(value, values) for key, value in data.items()}
    if isinstance(data, list):
        return [substitute(value, values) for value in data]
    if isinstance(data, str):
        for name, value in values.items():
            data = data.replace("{{" + name + "}}", value)
    return data


def render(template: Json, system: str, home: str, claude_dir: str) -> object:
    parts = {"macos": ["macos"], "linux": ["linux"], "wsl2": ["linux", "wsl2"]}[system]
    result: object = template["common"]
    for part in parts:
        result = merge(result, template[part])
    return substitute(result, {"home": home, "claude_dir": claude_dir})


def wanted(rendered: object, local: Json) -> object:
    """Returns the template without the entries of `remove`, plus the local file."""
    own = {key: value for key, value in local.items() if key != "remove"}
    return merge(take_out(rendered, local.get("remove", {})), own)


def record(before: object, after: object, path: KeyPath, state: State) -> None:
    """Notes what turns `before` into `after`."""
    if isinstance(after, dict) and isinstance(before, dict):
        for key, value in after.items():
            if key in before:
                record(before[key], value, [*path, key], state)
            elif isinstance(value, (dict, list)):
                state.created.append([*path, key])
                record(type(value)(), value, [*path, key], state)
            else:
                state.replaced.append({"path": [*path, key], "after": value})
    elif isinstance(after, list) and isinstance(before, list):
        state.added.extend({"path": path, "value": v} for v in after if v not in before)
    elif before != after or type(before) is not type(after):
        state.replaced.append({"path": path, "before": before, "after": after})


def parent_of(data: Json, path: KeyPath) -> Json | None:
    node: object = data
    for key in path[:-1]:
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node if isinstance(node, dict) else None


def undo(current: Json, state: State) -> tuple[Json, list[str]]:
    """Takes back what the state records. Returns the data and the values left alone."""
    data = copy.deepcopy(current)
    kept = []
    for entry in state.added:
        path, value = list(entry["path"]), entry["value"]  # type: ignore[call-overload]  # apply wrote it
        parent = parent_of(data, path)
        items = parent.get(path[-1]) if parent is not None else None
        if isinstance(items, list) and value in items:
            items.remove(value)
    for entry in state.replaced:
        path = list(entry["path"])  # type: ignore[call-overload]  # apply wrote it
        parent = parent_of(data, path)
        if parent is None or path[-1] not in parent:
            continue
        if parent[path[-1]] != entry["after"]:
            kept.append(".".join(path))
        elif "before" in entry:
            parent[path[-1]] = entry["before"]
        else:
            del parent[path[-1]]
    for path in sorted(state.created, key=len, reverse=True):
        parent = parent_of(data, path)
        if parent is not None and parent.get(path[-1]) in ({}, []):
            del parent[path[-1]]
    return data, kept


def keep_order(new: object, old: object) -> object:
    """Returns `new` with the entries of its lists in the order they had in `old`."""
    if isinstance(new, dict) and isinstance(old, dict):
        keys = [k for k in old if k in new] + [k for k in new if k not in old]
        return {k: keep_order(new[k], old[k]) if k in old else new[k] for k in keys}
    if isinstance(new, list) and isinstance(old, list):
        return [v for v in old if v in new] + [v for v in new if v not in old]
    return new


def plan_apply(current: Json, state: State, desired: object, had_file: bool) -> tuple[Json, State]:
    base, _ = undo(current, state)
    result = as_object(merge(base, desired))
    first = state == State(program=state.program)
    fresh = State(had_file=had_file if first else state.had_file, program=state.program)
    record(base, result, [], fresh)
    return as_object(keep_order(result, current)), fresh


def as_object(data: object) -> Json:
    if not isinstance(data, dict):
        raise RefusedError("the settings are not a JSON object")
    return data


def read_object(path: Path) -> Json | None:
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None
    try:
        data = json.loads(text)
    except json.JSONDecodeError as error:
        raise RefusedError(f"{path}:{error.lineno}: not valid JSON: {error.msg}") from error
    if not isinstance(data, dict):
        raise RefusedError(f"{path}: not a JSON object")
    return data


def read_state(path: Path, program: str) -> State:
    data = read_object(path)
    if data is None:
        return State(program=program)
    try:
        state = State(**data)  # type: ignore[arg-type]  # a wrong key raises below
    except TypeError as error:
        raise RefusedError(f"{path}: not a state file of this script") from error
    if state.program != program:
        raise RefusedError(
            f"{path}: this folder has the settings of {state.program}. "
            f"Use --program {state.program} or another folder."
        )
    return state


def write_state(folder: Path, state: State) -> None:
    data = {key: value for key, value in vars(state).items() if value is not None}
    write(folder / STATE, dump(data))


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def dump(data: object) -> str:
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def write(path: Path, text: str) -> None:
    """Replaces a file at once. A symlink is followed and the file mode is kept."""
    target = Path(os.path.realpath(path))
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o600
    handle, name = tempfile.mkstemp(dir=target.parent, prefix=target.name, suffix=".tmp")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(text)
        Path(name).chmod(mode)
        Path(name).replace(target)
    finally:
        Path(name).unlink(missing_ok=True)


def show_diff(path: Path, new: str) -> None:
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    sys.stdout.writelines(
        difflib.unified_diff(
            old.splitlines(keepends=True),
            new.splitlines(keepends=True),
            str(path),
            f"{path} (new)",
        )
    )


def confirmed() -> bool:
    try:
        return input("Write? [y/N] ").strip().lower() in ("y", "yes")
    except EOFError:
        return False


def version_of(command: str) -> tuple[int, ...] | None:
    try:
        result = subprocess.run(
            [command, "--version"], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.search(r"(\d+)\.(\d+)\.(\d+)", result.stdout)
    return tuple(int(part) for part in found.groups()) if found else None


def claude_version() -> tuple[int, ...] | None:
    return version_of("claude")


def too_old(name: str, version: tuple[int, ...] | None, minimum: tuple[int, ...]) -> list[str]:
    if version is not None and version >= minimum:
        return []
    return [f"Install {name} {'.'.join(str(part) for part in minimum)} or newer."]


def missing(system: str, folder: str, settings: Json) -> list[str]:
    """Returns what a person still has to install or create for Claude Code."""
    lines = []
    if system != "macos":
        for program, package in (("bwrap", "bubblewrap"), ("socat", "socat")):
            if shutil.which(program) is None:
                lines.append(f"Install the package {package}: without it no session starts.")
        sandbox = settings.get("sandbox")
        filesystem = sandbox.get("filesystem") if isinstance(sandbox, dict) else None
        paths = filesystem.get("allowWrite") if isinstance(filesystem, dict) else None
        absent = [
            str(p)
            for p in (paths if isinstance(paths, list) else [])
            if "*" not in str(p) and not Path(os.path.expanduser(str(p))).exists()  # noqa: PTH111 - no raise without a home
        ]
        if absent:
            names = " ".join(p.replace(" ", "\\ ") for p in absent)
            lines.append(f"Create the directories that do not exist yet: mkdir -p {names}")
    lines += too_old("Claude Code", claude_version(), MINIMUM_CLAUDE)
    plugins = settings.get("enabledPlugins")
    if not isinstance(plugins, dict) or plugins.get(PLUGIN) is not True:
        prefix = f"CLAUDE_CONFIG_DIR={shlex.quote(folder)}"
        lines.append(
            "Install the plugin:\n"
            f"  {prefix} claude plugin marketplace add {MARKETPLACE}\n"
            f"  {prefix} claude plugin install {PLUGIN}"
        )
    return lines


def missing_codex(folder: str) -> list[str]:
    lines = too_old("Codex", version_of("codex"), MINIMUM_CODEX)
    if f'[plugins."{PLUGIN}"]' not in (read_text(Path(folder) / CONFIG) or ""):
        prefix = f"CODEX_HOME={shlex.quote(folder)}"
        lines.append(
            "Install the plugin, then trust its hooks in /hooks:\n"
            f"  {prefix} codex plugin marketplace add {MARKETPLACE}\n"
            f"  {prefix} codex plugin add {PLUGIN}"
        )
    return lines


def missing_antigravity(folder: str) -> list[str]:
    lines = too_old("Antigravity CLI", version_of("agy"), MINIMUM_ANTIGRAVITY)
    if not (Path(folder) / "config" / "plugins" / "guardrails").is_dir():
        flag = f"--gemini_dir={shlex.quote(folder)}"
        lines.append(f"Install the plugin:\n  agy {flag} plugin install {PLUGIN_URL}")
    return lines


def missing_copilot(system: str, folder: str) -> list[str]:
    lines = []
    if system != "macos":
        for program, package in (("bwrap", "bubblewrap"), ("slirp4netns", "slirp4netns")):
            if shutil.which(program) is None:
                lines.append(f"Install the package {package}: the sandbox of Copilot needs it.")
    lines += too_old("GitHub Copilot CLI", version_of("copilot"), MINIMUM_COPILOT)
    prefix = f"COPILOT_HOME={shlex.quote(folder)}"
    lines.append(
        "Install the plugin, unless the folder has it:\n"
        f"  {prefix} copilot plugin marketplace add {MARKETPLACE}\n"
        f"  {prefix} copilot plugin install {PLUGIN}"
    )
    return lines


@dataclass(frozen=True)
class Shared:
    """The rules that every program gets, as Claude Code names them."""

    # The words that a command starts with.
    forbidden: list[list[str]]
    ask: list[list[str]]
    # Paths without a pattern that nothing may read.
    closed: list[str]
    # File names, with patterns, that nothing may read in any folder below the home folder.
    names: list[str]
    writable: list[str]
    variables: list[str]
    hosts: list[str]


def prefixes(rules: list[str]) -> list[list[str]]:
    """Returns the words of each rule `Bash(<words>*)` that is a plain prefix.

    The other rules stay with the hooks. A rule on the prefix `env`, which the template
    has without `*`, would also block `env A=1 command`.
    """
    found = (re.fullmatch(r"Bash\(([^*]+)\*\)", rule) for rule in rules)
    return [match.group(1).split() for match in found if match]


def shared_rules(system: str, home: str) -> Shared:
    template = read_template(TEMPLATE)
    data: Any = render(template, system, home, "")  # the shape of the template of this repository
    sandbox, permissions = data["sandbox"], data["permissions"]
    deny_read = sandbox["filesystem"]["denyRead"]
    hidden = [entry["path"] for entry in sandbox["credentials"]["files"]]
    return Shared(
        forbidden=prefixes(permissions["deny"]),
        ask=prefixes(permissions["ask"]),
        closed=hidden + [path for path in deny_read if "*" not in path],
        names=[path[len("~/**/") :] for path in deny_read if path.startswith("~/**/")],
        writable=[p for p in sandbox["filesystem"]["allowWrite"] if "*" not in p],
        variables=[entry["name"] for entry in sandbox["credentials"]["envVars"]],
        hosts=[host.strip("[]") for host in sandbox["network"]["deniedDomains"]],
    )


def read_template(path: Path) -> Json:
    template = read_object(path)
    if template is None:
        raise RefusedError(f"{path} is missing")
    return template


def render_claude(system: str, home: str, folder: str) -> object:
    return render(read_template(TEMPLATE), system, home, folder)


def render_codex(system: str, home: str, folder: str) -> object:
    shared = shared_rules(system, home)
    filesystem: Json = dict.fromkeys(shared.closed, "deny")
    filesystem.update({f"~/**/{name}": "deny" for name in shared.names})
    filesystem[":workspace_roots"] = {f"**/{name}": "deny" for name in shared.names}
    filesystem.update(dict.fromkeys(shared.writable, "write"))
    generated: Json = {
        "config": {
            "shell_environment_policy": {"filters": dict.fromkeys(shared.variables, "exclude")},
            "permissions": {
                "guardrails": {
                    "filesystem": filesystem,
                    "network": {"domains": dict.fromkeys(shared.hosts, "deny")},
                }
            },
        },
        "rules": {"forbidden": shared.forbidden, "prompt": shared.ask},
    }
    template = substitute(read_template(TEMPLATES / "codex.json"), {"home": home})
    return merge(template, generated)


def render_antigravity(system: str, home: str, folder: str) -> object:
    shared = shared_rules(system, home)

    def absolute(path: str) -> str:
        return home + path[1:] if path.startswith("~/") else path

    deny = [f"command({' '.join(words)})" for words in shared.forbidden]
    deny += [f"read_file({absolute(path)})" for path in shared.closed]
    deny += [f"read_file({name})" for name in shared.names if "*" not in name]
    generated: Json = {
        "permissions": {
            "deny": deny,
            "ask": [f"command({' '.join(words)})" for words in shared.ask],
            "allow": [f"write_file({absolute(path)})" for path in shared.writable],
        }
    }
    template = read_template(TEMPLATES / "antigravity.json")
    return merge(substitute(template, {"home": home, "folder": folder}), generated)


def render_copilot(system: str, home: str, folder: str) -> object:
    """Returns every path of the rules. `existing_paths` takes out those that are not there."""
    shared = shared_rules(system, home)
    # Not `~/.cache` as a whole. Copilot grants the caches of common tools by itself.
    writable = [
        path
        for path in shared.writable
        if not any(f"{cache}/".startswith(f"{path}/") for cache in COPILOT_CACHES)
    ]
    generated: Json = {
        "sandbox": {
            "userPolicy": {
                "filesystem": {
                    "deniedPaths": shared.closed,
                    "readwritePaths": writable,
                },
                "network": {"blockedHosts": shared.hosts},
            }
        }
    }
    return merge(read_template(TEMPLATES / "copilot.json"), generated)


def path_list(settings: Json, name: str) -> list[str]:
    """Returns the list of paths at a dotted name, or an empty list when it is missing."""
    node: object = settings
    for key in name.split("."):
        node = node.get(key) if isinstance(node, dict) else None
    if node is None:
        return []
    if not isinstance(node, list) or not all(isinstance(path, str) for path in node):
        raise RefusedError(f"{name} is not a list of paths")
    return node


def without_removed(settings: Json, local: Json, name: str) -> list[str]:
    """Returns the list at a dotted name without the paths that `remove` names.

    `take_out` compares the text, and the rules write `~` where a person may write the path
    in full. A path that the local file itself adds stays.
    """
    removed = {
        os.path.expanduser(path)  # noqa: PTH111 - no raise without a home
        for path in path_list(as_object(local.get("remove", {})), name)
    }
    added = path_list(local, name)
    return [
        entry
        for entry in path_list(settings, name)
        if entry in added or os.path.expanduser(entry) not in removed  # noqa: PTH111
    ]


def existing_paths(settings: Json, local: Json) -> Json:
    """Writes the paths of the wanted settings as Copilot reads them.

    Copilot creates a denied path that is missing as a folder, so only an existing one is
    denied. This comes after the local file, so that its paths cannot get through either.
    """
    result = copy.deepcopy(settings)
    from_local = path_list(local, COPILOT_DENIED)
    denied = []
    for entry in without_removed(result, local, COPILOT_DENIED):
        path = os.path.expanduser(entry)  # noqa: PTH111 - no raise without a home
        # A pattern that matches more than 100 paths stops every sandboxed command.
        if "*" not in path and os.path.isabs(path) and os.path.exists(path):  # noqa: PTH110, PTH117 - no raise without access
            denied.append(path)
        elif entry in from_local:
            print(f"left out of deniedPaths, as it is no existing path without `*`: {entry}")
    writable = [
        os.path.expanduser(entry)  # noqa: PTH111 - no raise without a home
        for entry in without_removed(result, local, COPILOT_WRITABLE)
    ]
    filesystem: Any = result
    for key in ("sandbox", "userPolicy", "filesystem"):
        filesystem = filesystem[key]
    # `$` starts a variable in a path of Copilot, and `$$` stands for the character.
    for key, paths in (("deniedPaths", denied), ("readwritePaths", writable)):
        filesystem[key] = list(dict.fromkeys(path.replace("$", "$$") for path in paths))
    return result


def gone_paths(state: State, current: Json) -> list[str]:
    """Returns the denied paths that `apply` added and that do not exist anymore."""
    denied = path_list(current, COPILOT_DENIED)
    added = [str(e["value"]) for e in state.added if e["path"] == COPILOT_DENIED.split(".")]
    return [
        path
        for path in added
        if path in denied and not os.path.exists(path.replace("$$", "$"))  # noqa: PTH110 - no raise without access
    ]


def toml_key(key: str) -> str:
    return key if re.fullmatch(r"[A-Za-z0-9_-]+", key) else toml_value(key)


def toml_value(value: object) -> str:
    """Returns a string, a boolean or a whole number. A list is one of strings."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        # A JSON string is a TOML string, except that TOML does not allow a raw DEL.
        return json.dumps(value, ensure_ascii=False).replace("\x7f", "\\u007f")
    raise RefusedError(f"cannot write {value!r} into a file of Codex")


def toml_tables(data: Json, path: KeyPath) -> list[str]:
    """Returns one block of text for this table and each table in it."""
    lines = [
        f"{toml_key(key)} = {toml_value(value)}\n"
        for key, value in data.items()
        if not isinstance(value, dict)
    ]
    tables = [(key, value) for key, value in data.items() if isinstance(value, dict)]
    blocks = []
    if path and (lines or not tables):
        blocks.append(f"[{'.'.join(toml_key(key) for key in path)}]\n" + "".join(lines))
    elif lines:
        blocks.append("".join(lines))
    for key, value in tables:
        blocks += toml_tables(value, [*path, key])
    return blocks


def toml(data: Json) -> str:
    return "\n".join(toml_tables(data, []))


def toml_parts(data: Json) -> tuple[str, str]:
    """Returns the lines above the first table and the tables."""
    plain = {key: value for key, value in data.items() if not isinstance(value, dict)}
    return toml(plain), toml({k: v for k, v in data.items() if isinstance(v, dict)})


def codex_rules(rules: Json) -> str:
    unknown = sorted(set(rules) - set(DECISIONS))
    if unknown:
        raise RefusedError(f"rules has forbidden and prompt, not {', '.join(unknown)}")
    lines = ["# Written by scripts/guardrails.py of the plugin guardrails.\n"]
    for decision in DECISIONS:
        patterns = rules.get(decision, [])
        if not isinstance(patterns, list):
            raise RefusedError(f"rules.{decision} is not a list")
        for words in patterns:
            if not (words and isinstance(words, list) and all(isinstance(w, str) for w in words)):
                raise RefusedError(f"rules.{decision}: {words!r} is not a list of words")
            pattern = ", ".join(toml_value(word) for word in words)
            lines.append(f"prefix_rule(pattern=[{pattern}], decision={toml_value(decision)})\n")
    return "".join(lines)


def differences(wanted_data: object, actual: object, name: str = "") -> list[str]:
    """Names what `actual` lacks of the wanted data. Other keys and entries do not count."""
    if isinstance(wanted_data, dict) and (isinstance(actual, dict) or not wanted_data):
        found = []
        for key, value in wanted_data.items():
            child = f"{name}.{key}" if name else key
            found += differences(
                value, actual.get(key) if isinstance(actual, dict) else None, child
            )
        return found
    if isinstance(wanted_data, list) and (isinstance(actual, list) or not wanted_data):
        entries = actual if isinstance(actual, list) else []
        return [f"{name} lacks {value!r}" for value in wanted_data if value not in entries]
    if type(wanted_data) is type(actual) and wanted_data == actual:
        return []
    return [f"{name} is not {json.dumps(wanted_data, ensure_ascii=False)}"]


def codex_config(folder: Path) -> Json:
    """Asks `codex app-server` for the configuration that is in effect in the folder."""
    messages: list[Json] = [
        {
            "id": 1,
            "method": "initialize",
            "params": {"clientInfo": {"name": "guardrails", "version": "1"}},
        },
        {"method": "initialized"},
        {"id": 2, "method": "config/read", "params": {}},
    ]
    lines: queue.Queue[str] = queue.Queue()
    with tempfile.TemporaryFile("w+", encoding="utf-8") as errors:
        process = subprocess.Popen(
            ["codex", "app-server"],
            cwd=folder,
            env={**os.environ, "CODEX_HOME": str(folder)},
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=errors,
            encoding="utf-8",
            errors="replace",
            # `codex` can be a launcher. The group takes what it started with it.
            start_new_session=True,
        )
        assert process.stdin is not None  # noqa: S101 - for mypy, stdin is a pipe
        assert process.stdout is not None  # noqa: S101 - for mypy, stdout is a pipe
        output = process.stdout

        def read() -> None:
            for line in output:
                lines.put(line)
            lines.put("")

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        try:
            # The server stops at the end of its input, so the pipe stays open. A server
            # that ended already says why below.
            with contextlib.suppress(BrokenPipeError):
                process.stdin.write("".join(json.dumps(message) + "\n" for message in messages))
                process.stdin.flush()
            while True:
                line = lines.get(timeout=CODEX_TIMEOUT)
                if not line:
                    errors.seek(0)
                    raise RefusedError(f"codex app-server ended: {errors.read().strip()}")
                answer = json.loads(line)
                if answer.get("id") == 2:
                    break
        except queue.Empty as error:
            raise RefusedError("codex app-server did not answer") from error
        except json.JSONDecodeError as error:
            raise RefusedError(f"codex app-server: {error}") from error
        finally:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(process.pid, signal.SIGKILL)
            process.wait()
            reader.join(timeout=5)
            with contextlib.suppress(BrokenPipeError):
                process.stdin.close()
            output.close()
    if "error" in answer:
        raise RefusedError(f"Codex: {answer['error'].get('message')}")
    return as_object(answer["result"]["config"])


@dataclass(frozen=True)
class Target:
    """One run of the script: the program, the folder and the system."""

    program: Program
    folder: Path
    system: str

    def local(self) -> Json:
        return read_object(self.folder / LOCAL) or {}

    def desired(self) -> Json:
        rendered = self.program.render(self.system, str(Path.home()), str(self.folder))
        local = self.local()
        return self.program.adjust(as_object(wanted(rendered, local)), local)

    def state(self) -> State:
        return read_state(self.folder / STATE, self.program.name)


def warn_account(target: Target) -> None:
    if target.folder.resolve() == (Path.home() / target.program.account).resolve():
        print(f"This is ~/{target.program.account}: every session on this account is affected.")


def report(found: list[str]) -> int:
    for line in found:
        print(line)
    print("not active" if found else "active")
    return 1 if found else 0


def apply_json(target: Target) -> int:
    path = target.folder / target.program.settings
    current = read_object(path)
    state = target.state()
    new, fresh = plan_apply(current or {}, state, target.desired(), had_file=current is not None)
    if new == current:
        print("nothing to change")
    else:
        show_diff(path, dump(new))
        warn_account(target)
        if not confirmed():
            print("not written")
            return 1
        # The state goes first: `remove` must know every entry that may be in the settings.
        write_state(target.folder, fresh)
        write(path, dump(new))
        print(f"written: {path}")
    for line in target.program.missing(target.system, str(target.folder), new):
        print(line)
    return 0


def delete(path: Path, folder: Path) -> None:
    """Deletes a file and the directory below the folder that it leaves empty."""
    path.unlink()
    if path.parent != folder and not any(path.parent.iterdir()):
        path.parent.rmdir()


def remove_json(target: Target) -> int:
    path = target.folder / target.program.settings
    if not (target.folder / STATE).exists():
        print(f"nothing to remove: {target.folder / STATE} is missing")
        return 0
    state = target.state()
    current = read_object(path)
    new, kept = undo(current or {}, state)
    for name in kept:
        print(f"{name} was changed after `apply` and stays")
    empty = not state.had_file and not new
    if current is not None and new != current:
        show_diff(path, "" if empty else dump(new))
        if not confirmed():
            print("not written")
            return 1
        if empty:
            delete(path, target.folder)
        else:
            write(path, dump(new))
        print(f"written: {path}")
    (target.folder / STATE).unlink()
    return 0


def check_json(target: Target) -> int:
    target.state()
    path = target.folder / target.program.settings
    current = read_object(path)
    if current is None:
        return report([f"{path} is missing"])
    return report(differences(target.desired(), current))


def apply_copilot(target: Target) -> int:
    code = apply_json(target)
    print(COPILOT_UNTRIED)
    return code


def check_copilot(target: Target) -> int:
    state = target.state()
    path = target.folder / target.program.settings
    current = read_object(path)
    if current is None:
        found = [f"{path} is missing"]
    else:
        found = differences(target.desired(), current)
        # A path that came or went since `apply`.
        stale = any(line.startswith(f"{COPILOT_DENIED} ") for line in found)
        gone = gone_paths(state, current)
        found += [
            f"{COPILOT_DENIED} has {entry!r}, which is gone and which Copilot can create "
            "as a folder"
            for entry in gone
        ]
        if stale or gone:
            found.append("Run `apply` again.")
    code = report(found)
    print(COPILOT_UNTRIED)
    return code


def codex_files(desired: Json) -> tuple[Json, str]:
    """Returns the configuration and the text of the rules file."""
    unknown = sorted(set(desired) - {"config", "rules"})
    if unknown:
        raise RefusedError(
            f"{LOCAL} of Codex has config, rules and remove, not {', '.join(unknown)}"
        )
    return as_object(desired["config"]), codex_rules(as_object(desired["rules"]))


def active_codex(folder: Path, config: Json, rules: str) -> list[str]:
    if shutil.which("codex") is None:
        return ["cannot be checked: codex is not installed"]
    found = []
    if read_text(folder / RULES) != rules:
        found.append(f"{folder / RULES} does not hold the rules")
    if not folder.is_dir():
        return [*found, f"{folder} is missing"]
    try:
        actual = codex_config(folder)
    except RefusedError as error:
        return [*found, str(error)]
    found += differences(config, actual)
    if actual.get("sandbox_mode") is not None:
        found.append("sandbox_mode is set, which switches the profile off")
    return found


def apply_codex(target: Target) -> int:
    folder = target.folder
    state = target.state()
    config, rules = codex_files(target.desired())
    text = toml(config)
    current = read_text(folder / CONFIG)
    # config.toml is the script's to write only when it holds nothing of anybody else.
    owned = current is None or not current.strip() or current == state.config
    files = {folder / RULES: rules}
    if owned:
        files[folder / CONFIG] = text
    changes = {path: new for path, new in files.items() if read_text(path) != new}
    if changes:
        for path, new in changes.items():
            show_diff(path, new)
        warn_account(target)
        if not confirmed():
            print("not written")
            return 1
        # The state goes first: `remove` must know every file that may be written.
        write_state(folder, State(program="codex", config=text if owned else None))
        for path, new in changes.items():
            write(path, new)
            print(f"written: {path}")
    elif owned:
        print("nothing to change")
    if not owned:
        print(f"{folder / CONFIG} holds other settings and stays as it is.")
        found = active_codex(folder, config, rules)
        if not found:
            print("The settings are active.")
        else:
            for line in found:
                print(line)
            head, tables = toml_parts(config)
            print(f"\nPut these lines above the first table:\n\n{head}")
            print(f"Put these tables at the end:\n\n{tables}")
            print(
                "Merge a table that the file has already by hand. Then run "
                f"`check`:\n  python3 {shlex.quote(sys.argv[0])} --program codex check "
                f"{shlex.quote(str(folder))}"
            )
    for line in target.program.missing(target.system, str(folder), config):
        print(line)
    return 0


def remove_codex(target: Target) -> int:
    folder = target.folder
    if not (folder / STATE).exists():
        print(f"nothing to remove: {folder / STATE} is missing")
        return 0
    state = target.state()
    current = read_text(folder / CONFIG)
    paths = [folder / RULES] if (folder / RULES).exists() else []
    if current is not None and current == state.config:
        paths.append(folder / CONFIG)
    elif current is not None and current.strip():
        config, _ = codex_files(target.desired())
        print(
            f"{folder / CONFIG} holds other settings and stays as it is. If you added "
            f"these settings, take them out by hand:\n\n{toml(config)}"
        )
    if paths:
        for path in paths:
            show_diff(path, "")
        if not confirmed():
            print("not written")
            return 1
        for path in paths:
            delete(path, folder)
            print(f"removed: {path}")
    (folder / STATE).unlink()
    return 0


def check_codex(target: Target) -> int:
    target.state()
    config, rules = codex_files(target.desired())
    return report(active_codex(target.folder, config, rules))


@dataclass(frozen=True)
class Program:
    """What differs between the programs."""

    name: str
    # The configuration folder that every session of the account uses.
    account: str
    # The settings file below the folder.
    settings: str
    # The wanted settings without the local file, from system, home and folder.
    render: Callable[[str, str, str], object]
    # What a person still has to do, from system, folder and settings.
    missing: Callable[[str, str, Json], list[str]]
    apply: Callable[[Target], int]
    remove: Callable[[Target], int]
    check: Callable[[Target], int]
    # Changes the wanted settings after the local file, from settings and local file.
    adjust: Callable[[Json, Json], Json] = lambda settings, local: settings


PROGRAMS = {
    program.name: program
    for program in (
        Program(
            "claude",
            ".claude",
            SETTINGS,
            render_claude,
            missing,
            apply_json,
            remove_json,
            check_json,
        ),
        Program(
            "codex",
            ".codex",
            CONFIG,
            render_codex,
            lambda system, folder, settings: missing_codex(folder),
            apply_codex,
            remove_codex,
            check_codex,
        ),
        Program(
            "antigravity",
            ".gemini",
            "antigravity-cli/settings.json",
            render_antigravity,
            lambda system, folder, settings: missing_antigravity(folder),
            apply_json,
            remove_json,
            check_json,
        ),
        Program(
            "copilot",
            ".copilot",
            SETTINGS,
            render_copilot,
            lambda system, folder, settings: missing_copilot(system, folder),
            apply_copilot,
            remove_json,
            check_copilot,
            existing_paths,
        ),
    )
}


def refuse_run(environ: dict[str, str], terminal: bool, os_name: str) -> None:
    if environ.get("WINDKRAFT_BRIEF_FILE"):
        raise RefusedError("this is a windkraft run, and guardrails never applies to windkraft")
    if os_name == "nt":
        raise RefusedError("native Windows is not supported, use WSL2")
    if not terminal:
        raise RefusedError("run this script in a terminal, so that you can answer its question")


def proc_version() -> str:
    try:
        return Path("/proc/version").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="guardrails.py", description=(__doc__ or "").split("\n")[0]
    )
    parser.add_argument(
        "--program",
        choices=tuple(PROGRAMS),
        default="claude",
        help="copilot is GitHub Copilot CLI, which is untried; default: %(default)s",
    )
    parser.add_argument(
        "action",
        choices=("apply", "check", "remove"),
        help="write the settings, say whether they are active, or take them back",
    )
    parser.add_argument(
        "folder",
        help="configuration folder, such as ~/.claude-work, ~/.codex-work or ~/.copilot-work",
    )
    args = parser.parse_args(argv)
    program = PROGRAMS[args.program]
    # Path.resolve follows symlinks and would change the folder. Path.expanduser raises
    # when there is no home.
    folder = Path(os.path.abspath(os.path.expanduser(args.folder)))  # noqa: PTH100, PTH111 - above
    try:
        # `check` asks nothing, so it needs no terminal.
        terminal = args.action == "check" or sys.stdin.isatty()
        refuse_run(dict(os.environ), terminal, os.name)
        target = Target(program, folder, detect_system(sys.platform, proc_version()))
        action = {"apply": program.apply, "check": program.check, "remove": program.remove}
        return action[args.action](target)
    except RefusedError as reason:
        print(f"guardrails: {reason}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"guardrails: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
