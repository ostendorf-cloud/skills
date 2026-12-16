# SPDX-License-Identifier: Apache-2.0
"""Tests of the layout and licence checks, on small trees in a temporary directory."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import checks  # noqa: E402

SKILL = """---
name: {name}
description: "Does one thing."
{licence}---

# {name}
"""


def write(root: Path, relative: str, text: str) -> None:
    file = root / relative
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def tree(root: Path, *, listed=("./skills/git/commit",), name="commit", licence=True) -> None:
    """Writes a minimal valid repository, with the given deviations."""
    write(root, "LICENSE", "Apache License\n")
    write(root, ".claude-plugin/plugin.json", json.dumps({"skills": list(listed)}))
    licence_line = "license: Apache-2.0\n" if licence else ""
    write(root, "skills/git/commit/SKILL.md", SKILL.format(name=name, licence=licence_line))
    write(root, "scripts/tool.py", "# SPDX-License-Identifier: Apache-2.0\n")


class Layout(unittest.TestCase):
    def check(self, **deviations) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root, **deviations)
            return checks.check_layout(root)

    def test_a_valid_tree_has_no_problem(self):
        self.assertEqual(self.check(), [])

    def test_a_skill_that_is_not_listed(self):
        self.assertTrue(any("is not listed" in problem for problem in self.check(listed=())))

    def test_a_listed_skill_without_a_file(self):
        problems = self.check(listed=("./skills/git/commit", "./skills/git/gone"))
        self.assertTrue(any("has no SKILL.md" in problem for problem in problems))

    def test_a_name_that_differs_from_the_directory(self):
        self.assertTrue(any("the name" in problem for problem in self.check(name="other")))

    def test_a_skill_at_the_wrong_depth(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root)
            write(root, "skills/commit/SKILL.md", SKILL.format(name="commit", licence=""))
            problems = checks.check_layout(root)
        self.assertTrue(any("is not at skills/" in problem for problem in problems))

    def test_two_skills_with_one_name(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root, listed=("./skills/git/commit", "./skills/repo/commit"))
            write(root, "skills/repo/commit/SKILL.md", SKILL.format(name="commit", licence=""))
            problems = checks.check_layout(root)
        self.assertTrue(any("the same name" in problem for problem in problems))

    def test_a_tree_without_a_skill(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write(root, ".claude-plugin/plugin.json", json.dumps({"skills": []}))
            problems = checks.check_layout(root)
        self.assertTrue(any("no skill found" in problem for problem in problems))

    def test_a_missing_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(len(checks.check_layout(Path(directory))), 1)


class Commits(unittest.TestCase):
    def test_an_unknown_base_is_a_finding(self):
        problems = checks.check_commits(ROOT, "no-such-ref", "HEAD")
        self.assertEqual(len(problems), 1)
        self.assertIn("cannot read the range", problems[0])


class Licences(unittest.TestCase):
    def test_a_valid_tree_has_no_problem(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root)
            self.assertEqual(checks.check_licences(root), [])

    def test_a_skill_without_the_licence_line(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root, licence=False)
            problems = checks.check_licences(root)
            self.assertTrue(any("frontmatter" in problem for problem in problems))

    def test_a_script_without_the_spdx_line(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root)
            write(root, "scripts/bare.py", "print('no header')\n")
            problems = checks.check_licences(root)
            self.assertEqual(len(problems), 1)
            self.assertIn("scripts/bare.py", problems[0])

    def test_a_missing_licence_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tree(root)
            (root / "LICENSE").unlink()
            self.assertIn("LICENSE is missing", checks.check_licences(root))


class Size(unittest.TestCase):
    def check(self, body_words: int, description: str = "Does one thing.") -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            text = f'---\nname: commit\ndescription: "{description}"\n---\n'
            text += " ".join(["word"] * body_words) + "\n"
            write(root, "skills/git/commit/SKILL.md", text)
            return checks.check_size(root)

    def test_a_body_at_the_limit_passes(self):
        self.assertEqual(self.check(checks.BODY_WORD_LIMIT), [])

    def test_a_body_one_word_over_the_limit_fails(self):
        problems = self.check(checks.BODY_WORD_LIMIT + 1)
        self.assertEqual(len(problems), 1)
        self.assertIn("words", problems[0])

    def test_the_frontmatter_does_not_count_as_body(self):
        long_description = "a" * checks.DESCRIPTION_LIMIT
        self.assertEqual(self.check(checks.BODY_WORD_LIMIT, long_description), [])

    def test_a_description_over_the_limit_fails(self):
        problems = self.check(1, "a" * (checks.DESCRIPTION_LIMIT + 1))
        self.assertEqual(len(problems), 1)
        self.assertIn("description", problems[0])


class Neutral(unittest.TestCase):
    def check(self, line: str) -> list[str]:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {"repository": "https://example.com/acme-widgets/skills"}
            write(root, ".claude-plugin/plugin.json", json.dumps(manifest))
            write(root, "skills/git/commit/SKILL.md", SKILL.format(name="commit", licence=line))
            return checks.check_neutral(root)

    def test_a_neutral_skill_passes(self):
        self.assertEqual(self.check("license: Apache-2.0\n"), [])

    def test_the_owner_name_fails(self):
        problems = self.check("metadata: for acme-widgets\n")
        self.assertEqual(len(problems), 1)
        self.assertIn("skills/git/commit/SKILL.md:4", problems[0])

    def test_a_long_part_of_the_owner_name_fails_in_any_case(self):
        self.assertEqual(len(self.check("metadata: made by Widgets\n")), 1)

    def test_a_short_part_of_the_owner_name_passes(self):
        self.assertEqual(self.check("metadata: reach the acme of craft\n"), [])

    def test_the_terms_come_from_the_repository_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = {"repository": "https://example.com/acme-widgets/skills"}
            write(root, ".claude-plugin/plugin.json", json.dumps(manifest))
            self.assertEqual(checks.forbidden_terms(root), ["acme-widgets", "widgets"])


class Frontmatter(unittest.TestCase):
    def test_reads_top_level_keys_only(self):
        text = '---\nname: a\ndescription: "b: c"\npaths:\n  - "x"\n---\nname: body\n'
        keys = checks.frontmatter(text)
        self.assertEqual(keys["name"], "a")
        self.assertEqual(keys["description"], "b: c")

    def test_a_file_without_frontmatter(self):
        self.assertEqual(checks.frontmatter("# title\n"), {})


if __name__ == "__main__":
    unittest.main()
