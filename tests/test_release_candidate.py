# SPDX-License-Identifier: Apache-2.0
"""Tests of the install of a release candidate, with every command replaced."""

import base64
import contextlib
import io
import json
import sys
import unittest
from collections.abc import Callable, Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import release_candidate  # noqa: E402 - after the path above

TAG = "candidate-0123456789ab"
TOKEN = "s3cret-token-value"  # noqa: S105 - made up, the tests look for it
ENV = {
    "RELEASE_TAG": TAG,
    "REPO_OWNER": "Owner",
    "CANDIDATE_NAMESPACE": "test-ns",
    "KUBECONFIG": "/tmp/kubeconfig",  # noqa: S108 - never opened
}


class Fake:
    """Records commands and their stdin. A command that starts like a key of `fail` raises. A
    command that starts like a key of `answers` returns that text."""

    def __init__(
        self, fail: dict[str, str] | None = None, answers: dict[str, str] | None = None
    ) -> None:
        self.calls: list[tuple[list[str], str | None]] = []
        self.fail = fail or {}
        self.answers = answers or {}

    def __call__(self, command: Sequence[str], stdin: str | None) -> str:
        self.calls.append((list(command), stdin))
        text = " ".join(command)
        for prefix, output in self.fail.items():
            if text.startswith(prefix):
                raise RuntimeError(output)
        for prefix, output in self.answers.items():
            if text.startswith(prefix):
                return output
        return ""

    def started(self, prefix: str) -> list[list[str]]:
        return [c for c, _ in self.calls if " ".join(c).startswith(prefix)]


def no_pages(namespace: str) -> list[str]:
    return []


class Diagnoses:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def __call__(self, namespace: str, release: str) -> None:
        self.calls.append((namespace, release))


class Install(unittest.TestCase):
    def command(self, registry_access: bool = False) -> list[str]:
        return release_candidate.install_command("test-ns", TAG, "Owner", registry_access)

    def test_the_install_goes_to_the_namespace_and_never_creates_it(self) -> None:
        command = self.command()
        self.assertEqual(command[command.index("--namespace") + 1], "test-ns")
        self.assertNotIn("--create-namespace", command)

    def test_the_install_waits_for_jobs_and_rolls_back(self) -> None:
        command = self.command()
        for flag in ("--wait", "--wait-for-jobs", "--rollback-on-failure", "--timeout"):
            self.assertIn(flag, command)

    def test_each_component_has_its_repository_and_the_candidate_tag(self) -> None:
        command = self.command()
        self.assertIn("landing.imageRepository=ghcr.io/owner/skills-landing", command)
        self.assertIn("docs.imageRepository=ghcr.io/owner/skills-docs", command)
        self.assertIn(f"landing.imageTag={TAG}", command)
        self.assertIn(f"docs.imageTag={TAG}", command)

    def test_the_chart_is_the_one_of_the_working_tree_with_the_hosts_values(self) -> None:
        command = self.command()
        self.assertIn(str(release_candidate.CHART), command)
        self.assertTrue(command[command.index("--values") + 1].endswith("hosts-values.yaml"))

    def test_the_pull_secret_is_named_only_when_there_is_one(self) -> None:
        self.assertFalse(any("imagePullSecrets" in a for a in self.command()))
        self.assertIn("imagePullSecrets[0].name=candidate-registry", self.command(True))


class Settings(unittest.TestCase):
    def test_valid_values_are_returned(self) -> None:
        self.assertEqual(release_candidate.settings(ENV), (TAG, "Owner", "test-ns"))

    def test_an_empty_value_is_refused(self) -> None:
        for key in ENV:
            with self.subTest(key=key), self.assertRaises(ValueError):
                release_candidate.settings({**ENV, key: ""})

    def test_a_tag_that_is_not_a_candidate_tag_is_refused(self) -> None:
        for tag in ("v1.2.3", "latest", "candidate-xyz", "candidate-0123456789abc"):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                release_candidate.settings({**ENV, "RELEASE_TAG": tag})

    def test_a_namespace_that_is_no_name_is_refused(self) -> None:
        for namespace in ("Test", "a b", "-a", "a;b"):
            with self.subTest(namespace=namespace), self.assertRaises(ValueError):
                release_candidate.settings({**ENV, "CANDIDATE_NAMESPACE": namespace})

    def test_main_refuses_without_running_a_command(self) -> None:
        run = Fake()
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(release_candidate.main({**ENV, "RELEASE_TAG": ""}, run), 1)
        self.assertEqual(run.calls, [])


class Run(unittest.TestCase):
    def go(
        self,
        run: Fake,
        token: str = "",
        pages: Callable[[str], list[str]] = no_pages,
        diagnose: Diagnoses | None = None,
    ) -> list[str]:
        return release_candidate.candidate(
            run, "test-ns", TAG, "Owner", token, pages, diagnose or Diagnoses()
        )

    def test_a_good_run_installs_tests_and_removes_the_release(self) -> None:
        run = Fake()
        self.assertEqual(self.go(run), [])
        order = [" ".join(c[:2]) for c, _ in run.calls]
        self.assertEqual(order[:3], ["helm upgrade", "helm test", "helm uninstall"])
        self.assertIn("--wait", run.started("helm uninstall")[0])

    def test_the_cleanup_runs_after_a_failed_install_and_the_state_is_printed(self) -> None:
        run = Fake(fail={"helm upgrade": "timed out"})
        diagnose = Diagnoses()
        with self.assertRaises(RuntimeError):
            self.go(run, TOKEN, diagnose=diagnose)
        self.assertEqual(len(run.started("helm uninstall")), 1)
        self.assertEqual(len(run.started("kubectl --namespace test-ns delete secret")), 1)
        self.assertEqual(diagnose.calls, [("test-ns", "candidate")])

    def test_what_is_left_after_a_failed_install_is_reported(self) -> None:
        run = Fake(
            fail={"helm upgrade": "timed out", "helm uninstall": "boom"},
            answers={"kubectl --namespace test-ns get": "pod/candidate-skills-docs-1\n"},
        )
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr), self.assertRaises(RuntimeError):
            self.go(run)
        self.assertIn("left in the namespace: pod/candidate-skills-docs-1", stderr.getvalue())
        self.assertIn("cleanup: boom", stderr.getvalue())

    def test_an_error_of_the_cleanup_does_not_replace_the_original_error(self) -> None:
        class Broken(Fake):
            def __call__(self, command: Sequence[str], stdin: str | None) -> str:
                if command[0] == "helm" and command[1] == "uninstall":
                    raise OSError("no helm")
                return super().__call__(command, stdin)

        run = Broken(fail={"helm test": "pod failed"})
        with (
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaisesRegex(RuntimeError, "pod failed"),
        ):
            self.go(run)

    def test_the_cleanup_runs_after_a_failed_test(self) -> None:
        run = Fake(fail={"helm test": "pod failed"})
        with self.assertRaises(RuntimeError):
            self.go(run)
        self.assertEqual(len(run.started("helm uninstall")), 1)

    def test_the_cleanup_runs_after_a_failed_page_request(self) -> None:
        def broken(namespace: str) -> list[str]:
            raise OSError("connection refused")

        run = Fake()
        with self.assertRaises(OSError):
            self.go(run, pages=broken)
        self.assertEqual(len(run.started("helm uninstall")), 1)

    def test_a_page_that_misses_its_text_is_a_finding_after_the_cleanup(self) -> None:
        run = Fake()
        findings = self.go(run, pages=lambda ns: ["landing /x: the answer does not hold 'y'"])
        self.assertEqual(findings, ["landing /x: the answer does not hold 'y'"])
        self.assertEqual(len(run.started("helm uninstall")), 1)

    def test_a_resource_that_is_left_is_a_finding(self) -> None:
        run = Fake(answers={"kubectl --namespace test-ns get": "pod/candidate-skills-docs-1\n"})
        findings = self.go(run)
        self.assertEqual(len(findings), 1)
        self.assertIn("pod/candidate-skills-docs-1", findings[0])

    def test_a_failed_uninstall_is_a_finding_and_the_secret_is_still_deleted(self) -> None:
        run = Fake(fail={"helm uninstall": "boom"})
        findings = self.go(run, TOKEN)
        self.assertEqual(len(findings), 1)
        self.assertEqual(len(run.started("kubectl --namespace test-ns delete secret")), 1)

    def test_the_leftover_check_reads_the_label_of_the_release(self) -> None:
        run = Fake()
        self.go(run)
        command = " ".join(run.started("kubectl --namespace test-ns get")[0])
        self.assertIn("app.kubernetes.io/instance=candidate", command)


class Token(unittest.TestCase):
    def test_the_token_is_in_no_command_and_only_in_the_stdin_of_the_secret(self) -> None:
        run = Fake(fail={"helm test": "pod failed"})
        with self.assertRaises(RuntimeError):
            release_candidate.candidate(run, "test-ns", TAG, "Owner", TOKEN, no_pages, Diagnoses())
        for command, _ in run.calls:
            self.assertNotIn(TOKEN, " ".join(command))
        with_stdin = [(c, i) for c, i in run.calls if i is not None]
        self.assertEqual(len(with_stdin), 1)
        command, stdin = with_stdin[0]
        self.assertEqual(command[-3:], ["apply", "-f", "-"])
        manifest = json.loads(stdin or "")
        encoded = manifest["data"][".dockerconfigjson"]
        self.assertIn(TOKEN, base64.b64decode(encoded).decode())

    def test_without_a_token_there_is_no_secret(self) -> None:
        run = Fake()
        release_candidate.candidate(run, "test-ns", TAG, "Owner", "", no_pages, Diagnoses())
        self.assertEqual(run.started("kubectl --namespace test-ns apply"), [])
        self.assertTrue(all(i is None for _, i in run.calls))


class PortForward(unittest.TestCase):
    def test_the_port_is_read_from_the_line_of_kubectl(self) -> None:
        output = "Forwarding from 127.0.0.1:40123 -> 3000\nHandling connection for 40123\n"
        self.assertEqual(release_candidate.forwarded_port(output), 40123)

    def test_output_without_the_whole_line_gives_no_port(self) -> None:
        for output in ("", "error: unable to listen\n", "Forwarding from 127.0.0.1:401"):
            self.assertIsNone(release_candidate.forwarded_port(output), output)

    def test_kubectl_chooses_the_port_on_the_loopback(self) -> None:
        command = release_candidate.forward_command("docs", "ns")
        self.assertEqual(command[-1], ":3000")
        self.assertEqual(command[command.index("--address") + 1], "127.0.0.1")


if __name__ == "__main__":
    unittest.main()
