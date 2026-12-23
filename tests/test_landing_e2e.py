# SPDX-License-Identifier: Apache-2.0
"""Tests of the runs of the browser tests, with the command replaced."""

import contextlib
import io
import sys
import unittest
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import landing_e2e  # noqa: E402 - after the path above

PASSED = (0, "12 passed\n")
FAILED = (1, "1 failed\n")
ANSWERED = (1, "Error: http://127.0.0.1:1/en-US is already used, make sure that nothing is\n")
LOST = (
    1,
    "[WebServer] OSError: [Errno 98] Address already in use\n"
    "Error: Process from config.webServer was not able to start. Exit code: 1\n",
)
BROKEN = (1, "Error: Process from config.webServer was not able to start. Exit code: 1\n")


def runs(*results: tuple[int, str], env: dict[str, str] | None = None) -> tuple[int, int]:
    """The exit code and the number of runs, when the command gives these results in order."""
    remaining = list(results)

    def run(command: Sequence[str]) -> tuple[int, str]:
        return remaining.pop(0)

    with contextlib.redirect_stdout(io.StringIO()):
        code = landing_e2e.run_suite(env or {}, run)
    return code, len(results) - len(remaining)


class Runs(unittest.TestCase):
    def test_something_that_answers_before_the_start_leads_to_a_new_run(self) -> None:
        self.assertEqual(runs(ANSWERED, PASSED), (0, 2))

    def test_a_server_that_lost_the_port_leads_to_a_new_run(self) -> None:
        self.assertEqual(runs(LOST, PASSED), (0, 2))

    def test_a_failed_browser_test_is_not_repeated(self) -> None:
        self.assertEqual(runs(FAILED, PASSED), (1, 1))

    def test_another_start_error_is_not_repeated(self) -> None:
        self.assertEqual(runs(BROKEN, PASSED), (1, 1))

    def test_three_runs_are_the_limit(self) -> None:
        self.assertEqual(runs(LOST, ANSWERED, LOST, PASSED), (1, 3))

    def test_a_port_of_the_caller_allows_one_run(self) -> None:
        self.assertEqual(runs(LOST, PASSED, env={"LANDING_E2E_PORT": "1"}), (1, 1))

    def test_the_exit_code_is_passed_on(self) -> None:
        self.assertEqual(runs((7, "")), (7, 1))


class Output(unittest.TestCase):
    def test_stdout_and_stderr_are_printed_and_kept(self) -> None:
        program = "import sys; print('out', flush=True); print('err', file=sys.stderr); sys.exit(3)"
        printed = io.StringIO()
        with contextlib.redirect_stdout(printed):
            result = landing_e2e.run_printing([sys.executable, "-c", program])
        self.assertEqual(result, (3, "out\nerr\n"))
        self.assertEqual(printed.getvalue(), "out\nerr\n")


if __name__ == "__main__":
    unittest.main()
