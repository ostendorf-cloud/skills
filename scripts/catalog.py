# SPDX-License-Identifier: Apache-2.0
"""The catalog of the documentation and the data of the landing page, from the skills.

One page per group lists every skill with its description. The pages exist in English and in
German, and they are generated so that they cannot drift from the skills. The landing page reads
two files from `apps/landing/content/`: the groups with their skills and counts, and the text of
one skill, shown as it is. They are generated for the same reason.

Usage:
    python scripts/catalog.py write
    python scripts/catalog.py check

`write` writes the files. `check` writes nothing and fails when a file differs from what `write`
would write, or when a file of the catalog folders is not one of them.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from checks import frontmatter, skill_files

ROOT = Path(__file__).resolve().parent.parent

# The folder of the catalog below `docs/` and below `docs/de/`.
FOLDER = "03.catalog"
LANGUAGES = ("en", "de")

# The data of the landing page. The example is a short skill, shown on the page as it is.
LANDING_FOLDER = Path("apps/landing/content")
EXAMPLE_SKILL = "git/commit"

TEXTS: Mapping[str, Mapping[str, str]] = {
    "en": {
        "folder": "Catalog",
        "title": "Group {group}",
        "page": "The skills of the group {group}, with the description each one loads with.",
        "note": "",
        "paths": (
            "In Claude Code, a copy of this skill in a skill folder is listed only once a file "
            "that matches {paths} is in use."
        ),
        "install": (
            "Install only this skill: `npx skills add ostendorf-cloud/skills --skill {name}`."
        ),
    },
    "de": {
        "folder": "Katalog",
        "title": "Gruppe {group}",
        "page": (
            "Alle Skills der Gruppe {group}, jeweils mit der Beschreibung, "
            "anhand derer der Agent sie lädt."
        ),
        "note": "Die Beschreibungen sind Teil der Skills und deshalb auf Englisch.",
        "paths": (
            "Wenn du diesen Skill in einen Skill-Ordner von Claude Code kopierst, erscheint er "
            "erst in der Liste, sobald Claude eine Datei liest oder schreibt, die zu {paths} passt."
        ),
        "install": (
            "So installierst du nur diesen Skill: "
            "`npx skills add ostendorf-cloud/skills --skill {name}`."
        ),
    },
}


@dataclass(frozen=True)
class Skill:
    group: str
    name: str
    description: str
    paths: str


def read_skills(root: Path) -> list[Skill]:
    """Every skill, ordered by group and name."""
    skills = []
    for file in skill_files(root):
        keys = frontmatter(file.read_text(encoding="utf-8"))
        skills.append(
            Skill(
                group=file.parent.parent.name,
                name=file.parent.name,
                description=keys.get("description", ""),
                paths=keys.get("paths", ""),
            )
        )
    return sorted(skills, key=lambda skill: (skill.group, skill.name))


def groups(skills: Sequence[Skill]) -> dict[str, list[Skill]]:
    """The skills by group, in the order of the group names."""
    result: dict[str, list[Skill]] = {}
    for skill in skills:
        result.setdefault(skill.group, []).append(skill)
    return result


def format_paths(paths: str) -> str:
    """The globs of a skill, each in code, separated by commas."""
    return ", ".join(f"`{glob.strip()}`" for glob in paths.split(",") if glob.strip())


def render_page(language: str, group: str, skills: Sequence[Skill]) -> str:
    texts = TEXTS[language]
    lines = [
        "---",
        f"title: {texts['title'].format(group=group)}",
        f"description: {texts['page'].format(group=group)}",
        "icon: lucide:folder",
        "---",
        "",
    ]
    if texts["note"]:
        lines += [texts["note"], ""]
    for skill in skills:
        lines += [f"## {skill.name}", "", skill.description, ""]
        if skill.paths:
            lines += [texts["paths"].format(paths=format_paths(skill.paths)), ""]
        lines += [texts["install"].format(name=skill.name), ""]
    return "\n".join(lines).rstrip("\n") + "\n"


def render_navigation(language: str) -> str:
    return f"title: {TEXTS[language]['folder']}\nicon: lucide:library\n"


def render_landing_data(by_group: Mapping[str, Sequence[Skill]]) -> str:
    """The groups with their skills and the counts, for the landing page."""
    data = {
        "skills": sum(len(skills) for skills in by_group.values()),
        "groups": [
            {"name": group, "count": len(skills), "skills": [skill.name for skill in skills]}
            for group, skills in by_group.items()
        ],
        "example": f"skills/{EXAMPLE_SKILL}/SKILL.md",
    }
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def render(root: Path) -> dict[Path, str]:
    """Every generated file below the repository root, with its text."""
    by_group = groups(read_skills(root))
    files: dict[Path, str] = {
        LANDING_FOLDER / "catalog.json": render_landing_data(by_group),
        LANDING_FOLDER / "example-skill.md": (
            root / "skills" / EXAMPLE_SKILL / "SKILL.md"
        ).read_text(encoding="utf-8"),
    }
    for language in LANGUAGES:
        folder = Path("docs") / FOLDER if language == "en" else Path("docs/de") / FOLDER
        files[folder / ".navigation.yml"] = render_navigation(language)
        for number, (group, skills) in enumerate(by_group.items(), start=1):
            files[folder / f"{number}.{group}.md"] = render_page(language, group, skills)
    return files


def stale_files(root: Path, expected: Mapping[Path, str]) -> list[Path]:
    """Files in a catalog folder that `write` does not write."""
    found = []
    for folder in (Path("docs") / FOLDER, Path("docs/de") / FOLDER):
        directory = root / folder
        if directory.is_dir():
            found += [
                path.relative_to(root)
                for path in sorted(directory.iterdir())
                if path.is_file() and path.relative_to(root) not in expected
            ]
    return found


def check(root: Path) -> list[str]:
    """One line for each file that differs, is missing or must not be there."""
    expected = render(root)
    problems = []
    for path, text in sorted(expected.items()):
        target = root / path
        if not target.is_file():
            problems.append(f"{path.as_posix()}: missing, run: task catalog")
        elif target.read_text(encoding="utf-8") != text:
            problems.append(f"{path.as_posix()}: differs from the skills, run: task catalog")
    problems += [
        f"{path.as_posix()}: not generated, remove it" for path in stale_files(root, expected)
    ]
    return problems


def write(root: Path) -> list[Path]:
    """Writes the files and removes stale ones. Returns what changed."""
    expected = render(root)
    changed = []
    for path in stale_files(root, expected):
        (root / path).unlink()
        changed.append(path)
    for path, text in expected.items():
        target = root / path
        if not target.is_file() or target.read_text(encoding="utf-8") != text:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
            changed.append(path)
    return changed


def main(argv: Sequence[str]) -> int:
    if len(argv) == 2 and argv[1] == "write":
        for path in write(ROOT):
            print(f"catalog: wrote {path.as_posix()}")
        return 0
    if len(argv) == 2 and argv[1] == "check":
        problems = check(ROOT)
        for problem in problems:
            print(f"check catalog:{problem}", file=sys.stderr)
        return 1 if problems else 0
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
