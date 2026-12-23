# SPDX-License-Identifier: Apache-2.0
"""Runs the browser tests of the landing page, again when the port of its server was taken.

The Playwright config picks a free port and Playwright starts the server later, so another process
can take the port in between. Playwright starts its server once, so a new port needs a new run.
Only the messages about the port lead to one. A failed browser test is never repeated.

Usage:
    python scripts/landing_e2e.py
"""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COMMAND = ("pnpm", "--filter", "@skills/landing", "exec", "playwright", "test")
RUNS = 3

# Runs a command, prints its output and returns its exit code and the output.
Runner = Callable[[Sequence[str]], tuple[int, str]]


def port_taken(output: str) -> bool:
    """Whether Playwright says that something answered on the port before the start, or that the
    server lost the port."""
    if "is already used, make sure" in output:
        return True
    return "was not able to start" in output and "address already in use" in output.lower()


def run_printing(command: Sequence[str]) -> tuple[int, str]:
    """Runs a command in the repository and prints stdout and stderr line by line as they come."""
    lines: list[str] = []
    with subprocess.Popen(
        list(command),
        cwd=ROOT,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    ) as process:
        for line in process.stdout or ():
            print(line, end="", flush=True)
            lines.append(line)
    return process.returncode, "".join(lines)


def run_suite(env: Mapping[str, str], run: Runner = run_printing) -> int:
    """The exit code of the last run."""
    # A port that the caller sets would be the same in a new run.
    runs = 1 if env.get("LANDING_E2E_PORT") else RUNS
    for number in range(1, runs + 1):
        code, output = run(COMMAND)
        if code == 0 or number == runs or not port_taken(output):
            break
        print(f"landing e2e: the port was taken, run {number + 1} of {runs}", flush=True)
    return code


def main(argv: Sequence[str]) -> int:
    if len(argv) != 1:
        print("usage: landing_e2e.py", file=sys.stderr)
        return 2
    return run_suite(os.environ)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
