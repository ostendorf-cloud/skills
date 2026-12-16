# SPDX-License-Identifier: Apache-2.0
"""The checks of this repository. Each check is one subcommand.

Usage:
    python scripts/checks.py layout
    python scripts/checks.py licences
    python scripts/checks.py size
    python scripts/checks.py neutral
    python scripts/checks.py commits <base> <head>

A check prints one line per problem and exits with 1 when it found one.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "hooks"))

import commit_msg  # noqa: E402

MANIFEST = Path(".claude-plugin/plugin.json")

# A skill loads into the context of a model. These limits keep it small.
BODY_WORD_LIMIT = 300
DESCRIPTION_LIMIT = 240

# Parts of the repository owner's name shorter than this are too common to forbid.
MIN_TERM_LENGTH = 6
LICENCE_LINE = "license: Apache-2.0"
SPDX_LINE = "SPDX-License-Identifier: Apache-2.0"

# Files that must carry the SPDX line in their first five lines.
SPDX_GLOBS = (
    "hooks/*.py",
    "hooks/git/*",
    "scripts/*.py",
    "tests/*.py",
    ".github/workflows/*.yaml",
    "Taskfile.yaml",
)


def frontmatter(text: str) -> dict[str, str]:
    """Returns the top level keys of the frontmatter of a skill file."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return {}
    keys = {}
    for line in lines[1:]:
        if line == "---":
            break
        if line[:1] in (" ", "-", "#") or ":" not in line:
            continue
        key, _, value = line.partition(":")
        keys[key.strip()] = value.strip().strip('"')
    return keys


def skill_files(root: Path) -> list[Path]:
    return sorted(root.glob("skills/*/*/SKILL.md"))


def check_layout(root: Path) -> list[str]:
    """Every skill is listed in plugin.json and named after its directory."""
    manifest = root / MANIFEST
    if not manifest.is_file():
        return [f"{MANIFEST} is missing"]
    try:
        listed = set(json.loads(manifest.read_text(encoding="utf-8")).get("skills", []))
    except json.JSONDecodeError as error:
        return [f"{MANIFEST} is not valid JSON: {error}"]

    problems = []
    found = set()
    if not skill_files(root):
        problems.append("no skill found under skills/<group>/<name>/SKILL.md")
    for file in sorted(root.glob("skills/**/SKILL.md")):
        if file not in skill_files(root):
            relative = file.relative_to(root).as_posix()
            problems.append(f"{relative} is not at skills/<group>/<name>/SKILL.md")
    names: dict[str, str] = {}
    for file in skill_files(root):
        directory = file.parent.relative_to(root).as_posix()
        other = names.setdefault(file.parent.name, directory)
        if other != directory:
            problems.append(f"{directory} has the same name as {other}")
    for file in skill_files(root):
        directory = file.parent.relative_to(root).as_posix()
        entry = f"./{directory}"
        found.add(entry)
        keys = frontmatter(file.read_text(encoding="utf-8"))
        if entry not in listed:
            problems.append(f"{directory} is not listed in {MANIFEST}")
        if keys.get("name") != file.parent.name:
            problems.append(
                f"{directory}/SKILL.md: the name in the frontmatter is not {file.parent.name}"
            )
        if not keys.get("description"):
            problems.append(f"{directory}/SKILL.md: the description is missing")

    for entry in sorted(listed - found):
        problems.append(f"{MANIFEST} lists {entry}, which has no SKILL.md")
    return problems


def check_licences(root: Path) -> list[str]:
    """The licence file exists and every file carries its licence mark."""
    problems = []
    if not (root / "LICENSE").is_file():
        problems.append("LICENSE is missing")

    for file in skill_files(root):
        keys = frontmatter(file.read_text(encoding="utf-8"))
        if keys.get("license") != "Apache-2.0":
            relative = file.relative_to(root).as_posix()
            problems.append(f"{relative}: the line '{LICENCE_LINE}' is missing in the frontmatter")

    for pattern in SPDX_GLOBS:
        for file in sorted(root.glob(pattern)):
            if not file.is_file():
                continue
            head = file.read_text(encoding="utf-8", errors="replace").splitlines()[:5]
            if not any(SPDX_LINE in line for line in head):
                relative = file.relative_to(root).as_posix()
                problems.append(f"{relative}: the SPDX line is missing in the first five lines")
    return problems


def body(text: str) -> str:
    """Returns a skill file without its frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0] != "---":
        return text
    for index, line in enumerate(lines[1:], start=1):
        if line == "---":
            return "\n".join(lines[index + 1 :])
    return ""


def check_size(root: Path) -> list[str]:
    """Every skill stays within the word limit and the description limit."""
    problems = []
    for file in skill_files(root):
        text = file.read_text(encoding="utf-8")
        relative = file.relative_to(root).as_posix()
        words = len(body(text).split())
        if words > BODY_WORD_LIMIT:
            problems.append(f"{relative}: the body has {words} words, max {BODY_WORD_LIMIT}")
        description = frontmatter(text).get("description", "")
        if len(description) > DESCRIPTION_LIMIT:
            problems.append(
                f"{relative}: the description has {len(description)} characters, "
                f"max {DESCRIPTION_LIMIT}"
            )
    return problems


def forbidden_terms(root: Path) -> list[str]:
    """Returns the names a skill must not carry: the owner of this repository."""
    try:
        manifest = json.loads((root / MANIFEST).read_text(encoding="utf-8"))
    except OSError, json.JSONDecodeError:
        return []
    repository = str(manifest.get("repository", "")).rstrip("/")
    parts = repository.split("/")
    if len(parts) < 2:
        return []
    owner = parts[-2].lower()
    terms = {owner}
    terms.update(part for part in owner.replace("_", "-").split("-"))
    return sorted(term for term in terms if len(term) >= MIN_TERM_LENGTH)


def check_neutral(root: Path) -> list[str]:
    """No skill names the owner of this repository, so anyone can use it."""
    terms = forbidden_terms(root)
    problems = []
    for file in skill_files(root):
        relative = file.relative_to(root).as_posix()
        lines = file.read_text(encoding="utf-8").splitlines()
        for number, line in enumerate(lines, start=1):
            lowered = line.lower()
            for term in terms:
                if term in lowered:
                    problems.append(f"{relative}:{number}: names '{term}'")
                    break
    return problems


def git(root: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *arguments], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout


def check_commits(root: Path, base: str, head: str) -> list[str]:
    """Every commit of the range follows the commit rules."""
    problems = []
    try:
        commits = git(root, "rev-list", "--no-merges", f"{base}..{head}").split()
    except subprocess.CalledProcessError as error:
        return [f"cannot read the range {base}..{head}: {error.stderr.strip()}"]
    for commit in commits:
        message = git(root, "log", "-1", "--format=%B", commit)
        for problem in commit_msg.check(message):
            problems.append(f"{commit[:12]}: {problem}")
    return problems


def main(argv: list[str]) -> int:
    if len(argv) == 2 and argv[1] == "layout":
        name, problems = "layout", check_layout(ROOT)
    elif len(argv) == 2 and argv[1] == "licences":
        name, problems = "licences", check_licences(ROOT)
    elif len(argv) == 2 and argv[1] == "size":
        name, problems = "size", check_size(ROOT)
    elif len(argv) == 2 and argv[1] == "neutral":
        name, problems = "neutral", check_neutral(ROOT)
    elif len(argv) == 4 and argv[1] == "commits":
        name, problems = "commits", check_commits(ROOT, argv[2], argv[3])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    for problem in problems:
        print(f"check {name}: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
