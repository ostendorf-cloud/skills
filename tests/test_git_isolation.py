# SPDX-License-Identifier: Apache-2.0
"""The tests that run git leave the calling repository alone, also when GIT_* variables name it.

The calling repository here is a throwaway one with a linked worktree.
"""

import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import git_repository

TESTS = Path(__file__).resolve().parent

# This module is left out: it would start itself again.
MODULES = sorted(path.stem for path in TESTS.glob("test_*.py") if path.stem != Path(__file__).stem)


def setUpModule() -> None:
    unittest.enterModuleContext(git_repository.clean_environment())


def state(worktree: Path) -> dict[str, str]:
    return {
        "refs": git_repository.git(worktree, "for-each-ref"),
        "HEAD": git_repository.git(worktree, "symbolic-ref", "HEAD"),
        "index": git_repository.git(worktree, "ls-files", "--stage"),
        "config": git_repository.git(worktree, "config", "--local", "--list"),
    }


def run_as_called_from_a_repository(
    module: str,
) -> tuple[dict[str, str], dict[str, str], subprocess.CompletedProcess[str]]:
    """Run a test module with the variables of a worktree. Return its state before and after."""
    with tempfile.TemporaryDirectory() as directory:
        outer = Path(directory) / "outer"
        linked = Path(directory) / "linked"
        outer.mkdir()
        git_repository.git(outer, "init", "-b", "main")
        (outer / "file").write_text("x\n", encoding="utf-8")
        git_repository.git(outer, "add", "file")
        git_repository.git(outer, "commit", "-m", "docs: start")
        git_repository.git(outer, "worktree", "add", "-b", "linked", str(linked))
        git_dir = git_repository.git(linked, "rev-parse", "--absolute-git-dir").strip()
        before = state(linked)
        child = subprocess.run(
            [sys.executable, "-m", "unittest", module],
            cwd=TESTS,
            env={
                **os.environ,
                "GIT_DIR": git_dir,
                "GIT_WORK_TREE": str(linked),
                "GIT_INDEX_FILE": str(Path(git_dir) / "index"),
            },
            capture_output=True,
            text=True,
            check=False,
        )
        return before, state(linked), child


class CallingRepository(unittest.TestCase):
    def test_no_test_module_writes_into_the_repository_of_the_caller(self) -> None:
        self.assertTrue(MODULES, "found no test module")
        with ThreadPoolExecutor(max_workers=4) as pool:
            runs = pool.map(run_as_called_from_a_repository, MODULES)
            for module, (before, after, child) in zip(MODULES, runs, strict=True):
                with self.subTest(module):
                    self.assertEqual(after, before)
                    self.assertEqual(child.returncode, 0, child.stderr)


if __name__ == "__main__":
    unittest.main()
