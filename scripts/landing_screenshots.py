# SPDX-License-Identifier: Apache-2.0
"""Serves the landing page and takes screenshots of it for review.

Usage:
    python scripts/landing_screenshots.py <output folder>
"""

from __future__ import annotations

import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

import site_process

ROOT = Path(__file__).resolve().parent.parent


def server_environment(port: int) -> Mapping[str, str]:
    """The settings of the server for the screenshots: the build and a local address."""
    return {
        "STATIC_SERVER_DIR": str(ROOT / "apps" / "landing" / ".output" / "public"),
        "STATIC_SERVER_MANIFEST": str(ROOT / "build" / "landing" / "static-server.yaml"),
        "STATIC_SERVER_LISTEN_ADDR": f"127.0.0.1:{port}",
        "STATIC_SERVER_PUBLIC_URL": f"http://127.0.0.1:{port}",
        "STATIC_SERVER_VAR_DOCS_URL": "https://docs.example.com",
        "STATIC_SERVER_VAR_REPOSITORY_URL": "https://github.com/example/skills",
    }


def main(argv: Sequence[str]) -> int:
    if len(argv) != 2:
        print("usage: landing_screenshots.py <output folder>", file=sys.stderr)
        return 2
    out = Path(argv[1]).resolve()
    with site_process.serve("landing", server_environment) as port:
        command = [
            "pnpm", "--filter", "@skills/landing", "exec", "node",
            "scripts/screenshots.ts", f"http://127.0.0.1:{port}", str(out),
        ]  # fmt: skip
        return subprocess.run(command, check=False, cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main(sys.argv))
