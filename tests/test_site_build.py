# SPDX-License-Identifier: Apache-2.0
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import site_build  # noqa: E402 - after the path above


class ParseEnvironment(unittest.TestCase):
    def test_reads_pairs_and_skips_comments(self) -> None:
        text = "# comment\n\nA=1\nB=https://__ss_origin__.invalid/__ss_base__\n"
        self.assertEqual(
            site_build.parse_environment(text),
            {"A": "1", "B": "https://__ss_origin__.invalid/__ss_base__"},
        )

    def test_the_environment_files_hold_placeholders_only(self) -> None:
        for name in site_build.SITES:
            values = site_build.parse_environment(
                (ROOT / "build" / name / "build.env").read_text(encoding="utf-8")
            )
            self.assertEqual(values["NUXT_APP_BASE_URL"], "/__ss_base__/")
            self.assertTrue(all("__ss_" in value for value in values.values()), name)


class Verify(unittest.TestCase):
    def test_finds_missing_files_and_source_maps(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            public = Path(temp)
            (public / "index.html").write_text("x", encoding="utf-8")
            (public / "_nuxt").mkdir()
            (public / "_nuxt" / "a.js.map").write_text("{}", encoding="utf-8")
            self.assertIn("robots.txt", site_build.missing_files("docs", public))
            self.assertNotIn("index.html", site_build.missing_files("docs", public))
            self.assertEqual(site_build.source_maps(public), ["_nuxt/a.js.map"])

    def test_reports_a_file_with_the_name_of_an_old_cookie(self) -> None:
        for name, cookie in (("docs", "duxt_locale"), ("landing", "skills_locale")):
            with self.subTest(name), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                public = root / "apps" / name / ".output" / "public"
                for relative in site_build.EXPECTED[name]:
                    (public / relative).parent.mkdir(parents=True, exist_ok=True)
                    (public / relative).write_text("x", encoding="utf-8")
                errors = io.StringIO()
                with mock.patch.object(site_build, "ROOT", root), redirect_stderr(errors):
                    self.assertEqual(site_build.verify(name), 0)
                    (public / "a.js").write_text(f"const key = '{cookie}'", encoding="utf-8")
                    self.assertEqual(site_build.verify(name), 1)
                self.assertIn(f"a.js names the old cookie {cookie}", errors.getvalue())

    def test_reports_a_redirect_without_the_base_path_or_without_a_page(self) -> None:
        def page(script: str, refresh: str) -> str:
            return (
                f'<script>location.replace("{script}"+location.search+location.hash)</script>'
                f'<meta http-equiv="refresh" content="0; url={refresh}">'
            )

        good = "/__ss_base__/guides/x"
        cases = {
            "both correct": (page(good, good), []),
            "refresh only, with a slash": (
                f'<meta http-equiv="refresh" content="0; url={good}/">',
                [],
            ),
            "script without the base path": (
                page("/guides/x", good),
                ["guides/index.html redirects to /guides/x, without the base path"],
            ),
            "refresh without the base path": (
                page(good, "/guides/x"),
                ["guides/index.html redirects to /guides/x, without the base path"],
            ),
            "no such page": (
                page(f"{good}y", f"{good}y"),
                [f"guides/index.html redirects to {good}y, which is not in the build"],
            ),
        }
        for name, (text, expected) in cases.items():
            with self.subTest(name), tempfile.TemporaryDirectory() as temp:
                public = Path(temp)
                (public / "guides" / "x").mkdir(parents=True)
                (public / "guides" / "x" / "index.html").write_text("x", encoding="utf-8")
                (public / "guides" / "index.html").write_text(text, encoding="utf-8")
                self.assertEqual(site_build.redirect_problems(public), expected)

    def test_the_command_builds_one_app(self) -> None:
        self.assertEqual(site_build.build_command("docs")[:3], ["pnpm", "--filter", "@skills/docs"])


if __name__ == "__main__":
    unittest.main()
