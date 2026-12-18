# SPDX-License-Identifier: Apache-2.0
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import catalogue  # noqa: E402


def make_skill(root: Path, group: str, name: str, description: str, paths: str = "") -> None:
    directory = root / "skills" / group / name
    directory.mkdir(parents=True)
    lines = ["---", f"name: {name}", f'description: "{description}"']
    if paths:
        lines.append(f'paths: "{paths}"')
    lines += ["license: Apache-2.0", "---", "", "# body", ""]
    (directory / "SKILL.md").write_text("\n".join(lines), encoding="utf-8")


class CatalogueTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        make_skill(self.root, "web", "seo", "Rules for search engines.", "**/pages/**")
        make_skill(self.root, "web", "i18n", "Rules for languages.")
        make_skill(self.root, "git", "commit", "Rules for a commit.")

    def test_groups_and_skills_are_sorted(self) -> None:
        grouped = catalogue.groups(catalogue.read_skills(self.root))
        self.assertEqual(list(grouped), ["git", "web"])
        self.assertEqual([skill.name for skill in grouped["web"]], ["i18n", "seo"])

    def test_one_page_per_group_in_both_languages(self) -> None:
        files = {path.as_posix() for path in catalogue.render(self.root)}
        self.assertEqual(
            files,
            {
                "apps/landing/content/catalogue.json",
                "apps/landing/content/example-skill.md",
                "docs/03.catalogue/.navigation.yml",
                "docs/03.catalogue/1.git.md",
                "docs/03.catalogue/2.web.md",
                "docs/de/03.catalogue/.navigation.yml",
                "docs/de/03.catalogue/1.git.md",
                "docs/de/03.catalogue/2.web.md",
            },
        )

    def test_a_page_lists_every_skill_with_its_description(self) -> None:
        page = catalogue.render(self.root)[Path("docs/03.catalogue/2.web.md")]
        self.assertIn("title: Group web\n", page)
        self.assertIn("## i18n\n\nRules for languages.\n", page)
        self.assertIn("## seo\n\nRules for search engines.\n", page)
        self.assertIn("Loads for files that match `**/pages/**`.", page)
        self.assertNotIn(
            "Loads for files", catalogue.render(self.root)[Path("docs/03.catalogue/1.git.md")]
        )

    def test_the_landing_data_has_the_counts_and_the_example(self) -> None:
        files = catalogue.render(self.root)
        data = json.loads(files[Path("apps/landing/content/catalogue.json")])
        self.assertEqual(data["skills"], 3)
        self.assertEqual(
            data["groups"],
            [
                {"name": "git", "count": 1, "skills": ["commit"]},
                {"name": "web", "count": 2, "skills": ["i18n", "seo"]},
            ],
        )
        example = (self.root / "skills" / "git" / "commit" / "SKILL.md").read_text(encoding="utf-8")
        self.assertEqual(files[Path("apps/landing/content/example-skill.md")], example)

    def test_both_languages_have_the_same_structure(self) -> None:
        files = catalogue.render(self.root)
        english = files[Path("docs/03.catalogue/2.web.md")]
        german = files[Path("docs/de/03.catalogue/2.web.md")]
        self.assertEqual(english.count("\n## "), german.count("\n## "))
        self.assertIn("Die Skills der Gruppe web", german)

    def test_check_fails_until_written_and_passes_after(self) -> None:
        self.assertTrue(catalogue.check(self.root))
        catalogue.write(self.root)
        self.assertEqual(catalogue.check(self.root), [])

    def test_check_finds_a_changed_description(self) -> None:
        catalogue.write(self.root)
        make_description = self.root / "skills" / "git" / "commit" / "SKILL.md"
        make_description.write_text(
            make_description.read_text(encoding="utf-8").replace("a commit", "a change"),
            encoding="utf-8",
        )
        problems = catalogue.check(self.root)
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("1.git.md: differs" in problem for problem in problems))
        self.assertTrue(any("example-skill.md: differs" in problem for problem in problems))

    def test_write_removes_a_page_of_a_group_that_is_gone(self) -> None:
        make_skill(self.root, "ops", "releases", "Rules for releases.")
        catalogue.write(self.root)
        self.assertTrue((self.root / "docs" / "03.catalogue" / "3.web.md").exists())
        (self.root / "skills" / "ops" / "releases" / "SKILL.md").unlink()
        (self.root / "skills" / "ops" / "releases").rmdir()
        (self.root / "skills" / "ops").rmdir()
        self.assertTrue(any("not generated" in problem for problem in catalogue.check(self.root)))
        catalogue.write(self.root)
        self.assertEqual(catalogue.check(self.root), [])
        self.assertFalse((self.root / "docs" / "03.catalogue" / "3.web.md").exists())


if __name__ == "__main__":
    unittest.main()
