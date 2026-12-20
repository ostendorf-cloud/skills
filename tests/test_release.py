# SPDX-License-Identifier: Apache-2.0
"""Tests of the release steps, with every command replaced."""

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import release  # noqa: E402

DIGEST = "sha256:" + "a" * 64
DIGEST2 = "sha256:" + "c" * 64
DIGEST3 = "sha256:" + "d" * 64
REVISION = "b" * 40
NOW = datetime(2026, 12, 18, 12, 0, 0, tzinfo=UTC)
REPO = "Owner/skills"


class Recorder:
    """Records commands. A command that starts like a key of `fail` fails with its output.
    A command that starts like a key of `answers` returns that text."""

    def __init__(
        self, answers: dict[str, str] | None = None, fail: dict[str, str] | None = None
    ) -> None:
        self.commands: list[list[str]] = []
        self.answers = answers or {}
        self.fail = fail or {}

    def __call__(
        self, command: Sequence[str], env: Mapping[str, str] | None, stdin: str | None
    ) -> str:
        self.commands.append(list(command))
        text = " ".join(command)
        for prefix, output in self.fail.items():
            if text.startswith(prefix):
                raise subprocess.CalledProcessError(1, list(command), output=output)
        for prefix, output in self.answers.items():
            if text.startswith(prefix):
                return output
        return ""

    def started(self, prefix: str) -> list[list[str]]:
        return [c for c in self.commands if " ".join(c).startswith(prefix)]


class FailingPushes(Recorder):
    """A registry that refuses the first `count` pushes of a chart, as ghcr does for the first
    push of a new package. After a refused push the chart is still not there."""

    def __init__(self, count: int, answers: dict[str, str], fail: dict[str, str]) -> None:
        super().__init__(answers, fail)
        self.refusals = count

    def __call__(
        self, command: Sequence[str], env: Mapping[str, str] | None, stdin: str | None
    ) -> str:
        if list(command)[:2] == ["helm", "push"] and self.refusals > 0:
            self.refusals -= 1
            self.commands.append(list(command))
            raise subprocess.CalledProcessError(1, list(command), output="Error: not found")
        return super().__call__(command, env, stdin)


class Tags(unittest.TestCase):
    def test_a_release_tag_gives_its_version(self) -> None:
        self.assertEqual(release.version_from_tag("v1.2.3"), "1.2.3")
        self.assertEqual(release.version_from_tag("v1.2.3-rc.1"), "1.2.3-rc.1")

    def test_anything_else_is_refused(self) -> None:
        for tag in ("1.2.3", "v1.2", "latest", "v1.2.3; rm", ""):
            with self.subTest(tag=tag), self.assertRaises(ValueError):
                release.version_from_tag(tag)

    def test_publishing_needs_the_release_workflow(self) -> None:
        with self.assertRaises(ValueError):
            release.require_workflow({})
        with self.assertRaises(ValueError):
            release.require_workflow({"GITHUB_ACTIONS": "true", "GITHUB_WORKFLOW": "check"})
        release.require_workflow({"GITHUB_ACTIONS": "true", "GITHUB_WORKFLOW": "release"})

    def test_the_signer_identity_names_the_workflow_on_main(self) -> None:
        self.assertEqual(
            release.signer_identity(REPO),
            "https://github.com/Owner/skills/.github/workflows/release.yaml@refs/heads/main",
        )
        with self.assertRaises(ValueError):
            release.signer_identity("not a repository")


def metadata_writer(recorder: Recorder, unsigned: bool = False):
    """A runner that has no published version, writes the metadata of a build and, when
    `unsigned`, finds no signature."""

    def run(command: Sequence[str], env: Mapping[str, str] | None, stdin: str | None) -> str:
        recorder.commands.append(list(command))
        text = " ".join(command)
        if text.startswith("docker buildx imagetools inspect"):
            raise subprocess.CalledProcessError(1, list(command), output="manifest unknown")
        if text.startswith("cosign verify") and unsigned:
            raise subprocess.CalledProcessError(1, list(command), output="no signatures found")
        if text.startswith("docker buildx build"):
            metadata = json.dumps({"containerimage.digest": DIGEST})
            Path(command[command.index("--metadata-file") + 1]).write_text(metadata)
        return ""

    return run


class Build(unittest.TestCase):
    def test_the_image_has_one_tag_and_no_latest(self) -> None:
        command = release.build_command("landing", "1.2.3", REVISION, "Owner", "now")
        tags = [command[i + 1] for i, part in enumerate(command) if part == "--tag"]
        self.assertEqual(tags, ["ghcr.io/owner/skills-landing:1.2.3"])

    def test_the_docs_image_has_its_own_name_and_containerfile(self) -> None:
        command = release.build_command("docs", "1.2.3", REVISION, "Owner", "now")
        self.assertIn("ghcr.io/owner/skills-docs:1.2.3", command)
        self.assertIn("build/docs/Containerfile", command)

    def test_the_base_of_the_containerfile_is_not_overridden(self) -> None:
        command = release.build_command("docs", "1.2.3", REVISION, "Owner", "now")
        self.assertFalse(any(part.startswith("BASE=") for part in command))

    def test_the_local_build_has_both_platforms_and_pushes_nothing(self) -> None:
        command = release.build_command("landing", "1.2.3", REVISION, "Owner", "now")
        self.assertIn("linux/amd64,linux/arm64", command)
        for part in ("--push", "--sbom", "--provenance", "--output"):
            self.assertNotIn(part, command)

    def test_the_platform_build_pushes_by_digest_with_sbom_and_provenance(self) -> None:
        command = release.platform_command(
            "landing", "linux/arm64", "1.2.3", REVISION, "Owner", "now", "m.json"
        )
        self.assertEqual(command[command.index("--platform") + 1], "linux/arm64")
        output = command[command.index("--output") + 1]
        self.assertEqual(
            output,
            "type=image,name=ghcr.io/owner/skills-landing,"
            "push-by-digest=true,name-canonical=true,push=true",
        )
        self.assertNotIn("--tag", command)
        self.assertNotIn("--push", command)
        self.assertIn("mode=max", command)
        self.assertTrue(
            any(part.startswith("generator=docker/buildkit-syft-scanner") for part in command)
        )

    def test_the_digest_file_names_the_image_and_the_architecture(self) -> None:
        directory = Path("d")
        self.assertEqual(
            release.digest_file("landing", "linux/arm64", directory), directory / "landing-arm64"
        )
        with self.assertRaises(ValueError):
            release.digest_file("landing", "linux/riscv64", directory)


class Publish(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name) / "digests"

    def platform(
        self, run: release.Runner, name: str = "landing", platform: str = "linux/arm64"
    ) -> None:
        release.release_image_platform(
            run, name, platform, "v1.2.3", "Owner", REVISION, NOW, self.dir
        )

    def write_digests(self, name: str = "landing") -> None:
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / f"{name}-amd64").write_text(DIGEST)
        (self.dir / f"{name}-arm64").write_text(DIGEST2)

    def manifest(self, run: release.Runner, name: str = "landing") -> None:
        release.release_image_manifest(run, name, "v1.2.3", "Owner", REPO, self.dir)

    def test_the_local_image_step_builds_both_platforms_and_nothing_else(self) -> None:
        run = Recorder()
        release.release_image(run, "landing", "v1.2.3", "Owner", REVISION, NOW)
        self.assertEqual(len(run.commands), 1)
        self.assertEqual(run.commands[0][:3], ["docker", "buildx", "build"])
        self.assertIn("linux/amd64,linux/arm64", run.commands[0])

    def test_a_new_version_writes_the_digest_of_the_platform(self) -> None:
        recorder = Recorder()
        self.platform(metadata_writer(recorder))
        self.assertEqual(len(recorder.started("docker buildx build")), 1)
        self.assertEqual((self.dir / "landing-arm64").read_text(), DIGEST)
        self.assertEqual(recorder.started("cosign"), [])

    def test_a_published_version_is_not_built_again_and_its_digest_file_is_empty(self) -> None:
        run = Recorder(answers={"docker buildx imagetools inspect": DIGEST})
        self.platform(run, "docs", "linux/amd64")
        self.assertEqual(run.started("docker buildx build"), [])
        self.assertEqual((self.dir / "docs-amd64").read_text(), "")

    def test_the_manifest_has_both_digests_and_one_tag_and_is_signed(self) -> None:
        self.write_digests()
        recorder = Recorder()
        created = {"done": False}

        def run(command: Sequence[str], env: Mapping[str, str] | None, stdin: str | None) -> str:
            recorder.commands.append(list(command))
            text = " ".join(command)
            if text.startswith("docker buildx imagetools create"):
                created["done"] = True
            if text.startswith("docker buildx imagetools inspect"):
                if not created["done"]:
                    raise subprocess.CalledProcessError(1, list(command), output="not found")
                return DIGEST3
            if text.startswith("cosign verify"):
                raise subprocess.CalledProcessError(1, list(command), output="no signatures found")
            return ""

        self.manifest(run)
        self.assertEqual(
            recorder.started("docker buildx imagetools create"),
            [
                [
                    "docker", "buildx", "imagetools", "create",
                    "--tag", "ghcr.io/owner/skills-landing:1.2.3",
                    f"ghcr.io/owner/skills-landing@{DIGEST}",
                    f"ghcr.io/owner/skills-landing@{DIGEST2}",
                ]  # fmt: skip
            ],
        )
        self.assertEqual(
            recorder.started("cosign sign")[0],
            ["cosign", "sign", "--yes", f"ghcr.io/owner/skills-landing@{DIGEST3}"],
        )

    def test_a_published_version_is_only_signed_when_it_is_unsigned(self) -> None:
        run = Recorder(answers={"docker buildx imagetools inspect": DIGEST})
        self.manifest(run)
        self.assertEqual(run.started("docker buildx imagetools create"), [])
        self.assertEqual(run.started("cosign sign"), [])
        unsigned = Recorder(
            answers={"docker buildx imagetools inspect": DIGEST},
            fail={"cosign verify": "no signatures found"},
        )
        self.manifest(unsigned, "docs")
        self.assertEqual(unsigned.started("docker buildx imagetools create"), [])
        self.assertEqual(len(unsigned.started("cosign sign")), 1)

    def test_a_missing_empty_or_malformed_digest_stops_before_anything_is_created(self) -> None:
        cases = {
            "missing": None,
            "empty": "",
            "malformed": "sha256:abc",
        }
        for label, content in cases.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                self.dir = Path(tmp)
                (self.dir / "landing-amd64").write_text(DIGEST)
                if content is not None:
                    (self.dir / "landing-arm64").write_text(content)
                run = Recorder(fail={"docker buildx imagetools inspect": "manifest unknown"})
                with self.assertRaises(ValueError):
                    self.manifest(run)
                self.assertEqual(run.started("docker buildx imagetools create"), [])
                self.assertEqual(run.started("cosign sign"), [])

    def test_a_denied_answer_for_an_existing_package_is_an_error(self) -> None:
        run = Recorder(fail={"docker buildx imagetools inspect": "denied"})
        with self.assertRaises(subprocess.CalledProcessError):
            release.published_digest(run, "Owner", "skills-docs", "1.2.3")

    def test_a_denied_answer_for_a_package_that_does_not_exist_is_absent(self) -> None:
        run = Recorder(
            fail={"docker buildx imagetools inspect": "denied", "gh api": "HTTP 404: Not Found"}
        )
        self.assertIsNone(release.published_digest(run, "Owner", "skills-docs", "1.2.3"))

    def test_another_signature_error_stops_the_run(self) -> None:
        run = Recorder(fail={"cosign verify": "the transparency log is down"})
        with self.assertRaises(subprocess.CalledProcessError):
            release.sign_if_missing(run, "ghcr.io/owner/skills-docs", DIGEST, REPO)

    def test_the_metadata_needs_a_digest(self) -> None:
        self.assertEqual(
            release.digest_from_metadata(json.dumps({"containerimage.digest": DIGEST})), DIGEST
        )
        with self.assertRaises(ValueError):
            release.digest_from_metadata("{}")


class Main(unittest.TestCase):
    def run_main(self, *args: str, env: dict[str, str] | None = None) -> int:
        with (
            mock.patch.dict(os.environ, env or {}, clear=True),
            mock.patch.object(release, "subprocess_runner") as runner,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            result = release.main(["release.py", *args])
            self.runner = runner
        return result

    def test_the_platform_step_outside_the_workflow_is_refused(self) -> None:
        env = {"RELEASE_TAG": "v1.2.3", "REPO_OWNER": "Owner"}
        self.assertEqual(self.run_main("image-platform", "landing", "linux/arm64", env=env), 1)
        self.runner.assert_not_called()

    def test_the_manifest_step_outside_the_workflow_is_refused(self) -> None:
        env = {"RELEASE_TAG": "v1.2.3", "REPO_OWNER": "Owner"}
        self.assertEqual(self.run_main("image-manifest", "landing", env=env), 1)
        self.runner.assert_not_called()

    def test_publishing_the_local_image_step_is_refused(self) -> None:
        env = {"GITHUB_ACTIONS": "true", "GITHUB_WORKFLOW": "release", "RELEASE_TAG": "v1.2.3"}
        self.assertEqual(self.run_main("--publish", "image", "landing", env=env), 1)
        self.runner.assert_not_called()

    def test_a_platform_that_is_not_built_is_refused(self) -> None:
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            release.main(["release.py", "image-platform", "landing", "linux/riscv64"])


CHART = 'version: 1.2.3\nappVersion: "1.2.3"\n'


class Verify(unittest.TestCase):
    def test_a_tag_on_main_with_a_matching_chart_passes(self) -> None:
        release.verify_tag(Recorder(answers={"git show": CHART}), "v1.2.3")

    def test_a_chart_of_another_version_fails(self) -> None:
        run = Recorder(answers={"git show": 'version: 1.2.2\nappVersion: "1.2.3"\n'})
        with self.assertRaises(ValueError):
            release.verify_tag(run, "v1.2.3")

    def test_a_tag_off_main_fails(self) -> None:
        run = Recorder(fail={"git merge-base": ""}, answers={"git show": CHART})
        with self.assertRaises(ValueError):
            release.verify_tag(run, "v1.2.3")

    def test_the_chart_is_read_from_the_tag(self) -> None:
        run = Recorder(answers={"git show": CHART})
        release.verify_tag(run, "v1.2.3")
        self.assertEqual(
            run.started("git show")[0], ["git", "show", "refs/tags/v1.2.3:charts/skills/Chart.yaml"]
        )


class Chart(unittest.TestCase):
    def chart_file(self, text: str) -> Path:
        directory = Path(tempfile.mkdtemp())
        path = directory / "charts" / "skills" / "Chart.yaml"
        path.parent.mkdir(parents=True)
        path.write_text(text)
        return path

    def test_the_versions_of_the_chart_must_match_the_tag(self) -> None:
        release.check_chart_versions(CHART, "1.2.3")
        with self.assertRaises(ValueError):
            release.check_chart_versions(CHART, "1.2.4")

    def test_without_publish_the_chart_is_only_packaged(self) -> None:
        run = Recorder()
        release.release_chart(
            run, "v1.2.3", "Owner", REPO, False, chart_file=self.chart_file(CHART)
        )
        self.assertEqual(len(run.commands), 1)
        self.assertEqual(run.commands[0][:2], ["helm", "package"])

    def test_a_new_chart_is_pushed_and_signed(self) -> None:
        run = Recorder(
            fail={"helm pull": "not found", "cosign verify": "no signatures found"},
            answers={"helm push": f"Digest: {DIGEST}"},
        )
        release.release_chart(run, "v1.2.3", "Owner", REPO, True, chart_file=self.chart_file(CHART))
        self.assertEqual(len(run.started("helm push")), 1)
        self.assertEqual(
            run.started("cosign sign")[0],
            ["cosign", "sign", "--yes", f"ghcr.io/owner/charts/skills@{DIGEST}"],
        )

    def test_a_refused_first_push_is_tried_again_after_a_wait(self) -> None:
        run = FailingPushes(
            1,
            {"helm push": f"Digest: {DIGEST}"},
            {"helm pull": "not found", "cosign verify": "no signatures found"},
        )
        sleeps: list[float] = []
        release.release_chart(
            run,
            "v1.2.3",
            "Owner",
            REPO,
            True,
            chart_file=self.chart_file(CHART),
            sleep=sleeps.append,
        )
        self.assertEqual(len(run.started("helm push")), 2)
        self.assertEqual(sleeps, [release.CHART_PUSH_WAIT_SECONDS])
        self.assertEqual(len(run.started("cosign sign")), 1)

    def test_a_push_that_is_refused_every_time_fails_the_run(self) -> None:
        run = FailingPushes(99, {}, {"helm pull": "not found"})
        with self.assertRaises(subprocess.CalledProcessError):
            release.release_chart(
                run,
                "v1.2.3",
                "Owner",
                REPO,
                True,
                chart_file=self.chart_file(CHART),
                sleep=lambda _seconds: None,
            )
        self.assertEqual(len(run.started("helm push")), release.CHART_PUSH_ATTEMPTS)
        self.assertEqual(run.started("cosign sign"), [])

    def test_a_published_chart_is_never_pushed_again(self) -> None:
        run = Recorder(answers={"helm pull": f"Digest: {DIGEST}"})
        release.release_chart(run, "v1.2.3", "Owner", REPO, True, chart_file=self.chart_file(CHART))
        self.assertEqual(run.started("helm push"), [])

    def test_a_chart_that_does_not_match_the_tag_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            release.release_chart(
                Recorder(),
                "v1.2.3",
                "Owner",
                REPO,
                False,
                chart_file=self.chart_file('version: 0.0.0\nappVersion: "0.0.0"\n'),
            )


class PublishRelease(unittest.TestCase):
    def test_the_draft_becomes_public(self) -> None:
        run = Recorder()
        release.publish_release(run, "v1.2.3")
        self.assertEqual(run.commands, [["gh", "release", "edit", "v1.2.3", "--draft=false"]])

    def test_a_bad_tag_is_refused(self) -> None:
        with self.assertRaises(ValueError):
            release.publish_release(Recorder(), "latest")


if __name__ == "__main__":
    unittest.main()
