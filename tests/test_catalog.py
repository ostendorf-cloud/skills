# SPDX-License-Identifier: Apache-2.0
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import catalog

# The folder name is the URL path of the pages and stays as published.
FOLDER = catalog.FOLDER


def make_skill(root: Path, group: str, name: str, description: str, paths: str = "") -> None:
    directory = root / "skills" / group / name
    directory.mkdir(parents=True)
    lines = ["---", f"name: {name}", f'description: "{description}"']
    if paths:
        lines.append(f'paths: "{paths}"')
    lines += ["license: Apache-2.0", "---", "", "# body", ""]
    (directory / "SKILL.md").write_text("\n".join(lines), encoding="utf-8")


class CatalogTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        make_skill(self.root, "web", "seo", "Rules for search engines.", "**/pages/**")
        make_skill(self.root, "web", "i18n", "Rules for languages.")
        make_skill(self.root, "git", "commit", "Rules for a commit.")

    def test_groups_and_skills_are_sorted(self) -> None:
        grouped = catalog.groups(catalog.read_skills(self.root))
        self.assertEqual(list(grouped), ["git", "web"])
        self.assertEqual([skill.name for skill in grouped["web"]], ["i18n", "seo"])

    def test_one_page_per_group_in_both_languages(self) -> None:
        files = {path.as_posix() for path in catalog.render(self.root)}
        self.assertEqual(
            files,
            {
                "apps/landing/content/catalog.json",
                "apps/landing/content/example-skill.md",
                f"docs/{FOLDER}/.navigation.yml",
                f"docs/{FOLDER}/1.git.md",
                f"docs/{FOLDER}/2.web.md",
                f"docs/de/{FOLDER}/.navigation.yml",
                f"docs/de/{FOLDER}/1.git.md",
                f"docs/de/{FOLDER}/2.web.md",
            },
        )

    def test_a_page_lists_every_skill_with_its_description(self) -> None:
        page = catalog.render(self.root)[Path(f"docs/{FOLDER}/2.web.md")]
        self.assertIn("title: Group web\n", page)
        self.assertIn("## i18n\n\nRules for languages.\n", page)
        self.assertIn("## seo\n\nRules for search engines.\n", page)
        self.assertIn(
            "In Claude Code, a copy of this skill in a skill folder is listed only once a file "
            "that matches `**/pages/**` is in use.",
            page,
        )
        self.assertNotIn(
            "a copy of this skill", catalog.render(self.root)[Path(f"docs/{FOLDER}/1.git.md")]
        )
        self.assertIn(
            "Wenn du diesen Skill in einen Skill-Ordner von Claude Code kopierst, erscheint er "
            "erst in der Liste, sobald Claude eine Datei liest oder schreibt, die zu "
            "`**/pages/**` passt.",
            catalog.render(self.root)[Path(f"docs/de/{FOLDER}/2.web.md")],
        )

    def test_the_landing_data_has_the_counts_and_the_example(self) -> None:
        files = catalog.render(self.root)
        data = json.loads(files[Path("apps/landing/content/catalog.json")])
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
        files = catalog.render(self.root)
        english = files[Path(f"docs/{FOLDER}/2.web.md")]
        german = files[Path(f"docs/de/{FOLDER}/2.web.md")]
        self.assertEqual(english.count("\n## "), german.count("\n## "))
        self.assertIn("Alle Skills der Gruppe web", german)

    def test_check_fails_until_written_and_passes_after(self) -> None:
        self.assertTrue(catalog.check(self.root))
        catalog.write(self.root)
        self.assertEqual(catalog.check(self.root), [])

    def test_check_finds_a_changed_description(self) -> None:
        catalog.write(self.root)
        make_description = self.root / "skills" / "git" / "commit" / "SKILL.md"
        make_description.write_text(
            make_description.read_text(encoding="utf-8").replace("a commit", "a change"),
            encoding="utf-8",
        )
        problems = catalog.check(self.root)
        self.assertEqual(len(problems), 3)
        self.assertTrue(any("1.git.md: differs" in problem for problem in problems))
        self.assertTrue(any("example-skill.md: differs" in problem for problem in problems))

    def test_write_removes_a_page_of_a_group_that_is_gone(self) -> None:
        make_skill(self.root, "ops", "releases", "Rules for releases.")
        catalog.write(self.root)
        self.assertTrue((self.root / "docs" / FOLDER / "3.web.md").exists())
        (self.root / "skills" / "ops" / "releases" / "SKILL.md").unlink()
        (self.root / "skills" / "ops" / "releases").rmdir()
        (self.root / "skills" / "ops").rmdir()
        self.assertTrue(any("not generated" in problem for problem in catalog.check(self.root)))
        catalog.write(self.root)
        self.assertEqual(catalog.check(self.root), [])
        self.assertFalse((self.root / "docs" / FOLDER / "3.web.md").exists())


if __name__ == "__main__":
    unittest.main()
