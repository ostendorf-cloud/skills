# SPDX-License-Identifier: Apache-2.0
"""Writes the sandbox and the permissions of guardrails into one configuration folder.

Usage:
    python3 scripts/guardrails.py apply <folder>
    python3 scripts/guardrails.py remove <folder>

`apply` merges plugins/guardrails/settings/claude.json and <folder>/guardrails.local.json
into <folder>/settings.json, shows the difference and asks. <folder>/guardrails.state.json
records what the script added, and `remove` takes back exactly that. A person runs it in
a terminal: it refuses in a windkraft run.

Exit codes: 0 done or nothing to do, 1 not written after the question, 2 refused.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "plugins" / "guardrails" / "settings" / "claude.json"

SETTINGS = "settings.json"
LOCAL = "guardrails.local.json"
STATE = "guardrails.state.json"

PLUGIN = "guardrails@ostendorf-cloud-skills"
MARKETPLACE = "ostendorf-cloud/skills"
MINIMUM_CLAUDE = (2, 1, 345)

# JSON data: its shape is that of the settings of Claude Code, which this script only merges.
Json = dict[str, object]
KeyPath = list[str]


class RefusedError(Exception):
    """The reason why the script does nothing."""


@dataclass
class State:
    """What `apply` changed, so that `remove` can take back exactly that."""

    had_file: bool = True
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
    """Returns data without the list entries that `remove` names, in the same shape."""
    if isinstance(data, dict) and isinstance(remove, dict):
        return {k: take_out(v, remove[k]) if k in remove else v for k, v in data.items()}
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
    fresh = State(had_file=state.had_file if state != State() else had_file)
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


def read_state(path: Path) -> State:
    data = read_object(path)
    if data is None:
        return State()
    try:
        return State(**data)  # type: ignore[arg-type]  # a wrong key raises below
    except TypeError as error:
        raise RefusedError(f"{path}: not a state file of this script") from error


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


def claude_version() -> tuple[int, ...] | None:
    try:
        result = subprocess.run(
            ["claude", "--version"], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    found = re.match(r"(\d+)\.(\d+)\.(\d+)", result.stdout.strip())
    return tuple(int(part) for part in found.groups()) if found else None


def missing(system: str, folder: str, settings: Json) -> list[str]:
    """Returns what a person still has to install or create."""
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
    version = claude_version()
    if version is None or version < MINIMUM_CLAUDE:
        minimum = ".".join(str(part) for part in MINIMUM_CLAUDE)
        lines.append(f"Install Claude Code {minimum} or newer.")
    plugins = settings.get("enabledPlugins")
    if not isinstance(plugins, dict) or plugins.get(PLUGIN) is not True:
        prefix = f"CLAUDE_CONFIG_DIR={shlex.quote(folder)}"
        lines.append(
            "Install the plugin:\n"
            f"  {prefix} claude plugin marketplace add {MARKETPLACE}\n"
            f"  {prefix} claude plugin install {PLUGIN}"
        )
    return lines


def apply(folder: Path, system: str) -> int:
    path = folder / SETTINGS
    current = read_object(path)
    local = read_object(folder / LOCAL) or {}
    state = read_state(folder / STATE)
    template = read_object(TEMPLATE)
    if template is None:
        raise RefusedError(f"{TEMPLATE} is missing")
    rendered = render(template, system, str(Path.home()), str(folder))
    new, fresh = plan_apply(
        current or {}, state, wanted(rendered, local), had_file=current is not None
    )
    if new == current:
        print("nothing to change")
    else:
        show_diff(path, dump(new))
        if folder.resolve() == (Path.home() / ".claude").resolve():
            print("This is ~/.claude: every session on this account is affected.")
        if not confirmed():
            print("not written")
            return 1
        # The state goes first: `remove` must know every entry that may be in the settings.
        write(folder / STATE, dump(vars(fresh)))
        write(path, dump(new))
        print(f"written: {path}")
    for line in missing(system, str(folder), new):
        print(line)
    return 0


def remove(folder: Path) -> int:
    path = folder / SETTINGS
    if not (folder / STATE).exists():
        print(f"nothing to remove: {folder / STATE} is missing")
        return 0
    state = read_state(folder / STATE)
    current = read_object(path)
    new, kept = undo(current or {}, state)
    for name in kept:
        print(f"{name} was changed after `apply` and stays")
    delete = not state.had_file and not new
    if current is not None and new != current:
        show_diff(path, "" if delete else dump(new))
        if not confirmed():
            print("not written")
            return 1
        if delete:
            path.unlink()
        else:
            write(path, dump(new))
        print(f"written: {path}")
    (folder / STATE).unlink()
    return 0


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
    parser = argparse.ArgumentParser(prog="guardrails.py", description=__doc__.split("\n")[0])
    parser.add_argument("action", choices=("apply", "remove"))
    parser.add_argument(
        "folder", help="configuration folder of Claude Code, such as ~/.claude-work"
    )
    args = parser.parse_args(argv)
    # Path.resolve follows symlinks and would change the folder. Path.expanduser raises
    # when there is no home.
    folder = Path(os.path.abspath(os.path.expanduser(args.folder)))  # noqa: PTH100, PTH111 - above
    try:
        refuse_run(dict(os.environ), sys.stdin.isatty(), os.name)
        if args.action == "remove":
            return remove(folder)
        return apply(folder, detect_system(sys.platform, proc_version()))
    except RefusedError as reason:
        print(f"guardrails: {reason}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"guardrails: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
