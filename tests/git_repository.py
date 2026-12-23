# SPDX-License-Identifier: Apache-2.0
"""Git for the tests that run it, on repositories in temporary directories.

Git sets variables such as GIT_DIR for a hook and for `git rebase --exec`. They name the
repository that called the tests and win over the working directory of a git call.
"""

import contextlib
import os
import subprocess
from pathlib import Path
from unittest import mock

IDENTITY = [
    "-c",
    "user.name=Jane Doe",
    "-c",
    "user.email=jane@example.com",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.hooksPath=/dev/null",
]


def git(root: Path, *arguments: str) -> str:
    result = subprocess.run(
        ["git", *IDENTITY, *arguments], cwd=root, check=True, capture_output=True, text=True
    )
    return result.stdout


def clean_environment() -> contextlib.AbstractContextManager[object]:
    """Remove every GIT_* variable from os.environ, also for the scripts under test."""
    kept = {name: value for name, value in os.environ.items() if not name.startswith("GIT_")}
    return mock.patch.dict(os.environ, kept, clear=True)
