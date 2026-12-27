# SPDX-License-Identifier: Apache-2.0
"""Builds the documentation and the landing page with the placeholders of their images.

The environment of a build is in `build/<site>/build.env`. The image build of a site reads the same
file, so a check never tests a build that differs from an image: there is one place for the
placeholders.

Usage:
    python scripts/site_build.py build docs|landing
    python scripts/site_build.py verify docs|landing
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITES = ("docs", "landing")

# What a built site must hold, below `.output/public`.
EXPECTED = {
    "docs": ("index.html", "robots.txt", "sitemap_index.xml", "200.html", "404.html"),
    "landing": (
        "index.html",
        "robots.txt",
        "sitemap.xml",
        "404.html",
        "en-US/index.html",
        "de-DE/index.html",
        "imprint/index.html",
        "privacy/index.html",
        "en-US/imprint/index.html",
        "de-DE/imprint/index.html",
        "en-US/privacy/index.html",
        "de-DE/privacy/index.html",
        "og/og-en-US.png",
        "og/og-de-DE.png",
    ),
}

# The names of the language cookies that the sites set once. No build names one again.
OLD_COOKIES = {"docs": "duxt_locale", "landing": "skills_locale"}

# The base path that every build gets from its `build.env`.
BASE = "/__ss_base__/"

# The two ways a redirect page names its target.
REFRESH = re.compile(r'<meta http-equiv="refresh" content="0; url=([^"]*)"')
SCRIPT = re.compile(r'<script>location\.replace\("([^"]*)"')


def parse_environment(text: str) -> dict[str, str]:
    """The `KEY=value` lines of an environment file. Blank lines and comments are skipped."""
    values: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if separator and key:
            values[key.strip()] = value.strip()
    return values


def build_command(name: str) -> list[str]:
    return ["pnpm", "--filter", f"@skills/{name}", "exec", "nuxt", "generate"]


def missing_files(name: str, public: Path) -> list[str]:
    """Files that the build of a site must have written and did not."""
    return [relative for relative in EXPECTED[name] if not (public / relative).is_file()]


def source_maps(public: Path) -> list[str]:
    """Source maps in a build. An image never ships them."""
    return sorted(path.relative_to(public).as_posix() for path in public.rglob("*.map"))


def old_cookies(name: str, public: Path) -> list[str]:
    """Files of a build that hold the name of the old language cookie of its site."""
    cookie = OLD_COOKIES[name].encode()
    return sorted(
        path.relative_to(public).as_posix()
        for path in public.rglob("*")
        if path.is_file() and cookie in path.read_bytes()
    )


def redirect_problems(public: Path) -> list[str]:
    """Targets of redirect pages that lack the base path or lead to no page of the build."""
    problems: list[str] = []
    for path in sorted(public.rglob("index.html")):
        text = path.read_text(encoding="utf-8")
        refresh = REFRESH.findall(text)
        if not refresh:
            continue
        relative = path.relative_to(public).as_posix()
        for target in dict.fromkeys(refresh + SCRIPT.findall(text)):
            if not target.startswith(BASE):
                problems.append(f"{relative} redirects to {target}, without the base path")
            elif not (public / target.removeprefix(BASE) / "index.html").is_file():
                problems.append(f"{relative} redirects to {target}, which is not in the build")
    return problems


def build(name: str, env: Mapping[str, str] | None = None) -> int:
    values = parse_environment((ROOT / "build" / name / "build.env").read_text(encoding="utf-8"))
    output = ROOT / "apps" / name / ".output"
    shutil.rmtree(output, ignore_errors=True)
    merged = {**os.environ, **(env or {}), **values}
    result = subprocess.run(build_command(name), check=False, env=merged, cwd=ROOT)
    return result.returncode


def verify(name: str) -> int:
    public = ROOT / "apps" / name / ".output" / "public"
    problems = [f"{name}: {relative} is missing" for relative in missing_files(name, public)]
    problems += [f"{name}: {relative} is a source map" for relative in source_maps(public)]
    problems += [
        f"{name}: {relative} names the old cookie {OLD_COOKIES[name]}"
        for relative in old_cookies(name, public)
    ]
    problems += [f"{name}: {problem}" for problem in redirect_problems(public)]
    for problem in problems:
        print(f"site build: {problem}", file=sys.stderr)
    return 1 if problems else 0


def main(argv: Sequence[str]) -> int:
    if len(argv) != 3 or argv[1] not in ("build", "verify") or argv[2] not in SITES:
        print("usage: site_build.py build|verify docs|landing", file=sys.stderr)
        return 2
    return build(argv[2]) if argv[1] == "build" else verify(argv[2])


if __name__ == "__main__":
    sys.exit(main(sys.argv))
