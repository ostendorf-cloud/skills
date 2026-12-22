# SPDX-License-Identifier: Apache-2.0
"""Tests of the layout of the plugin `guardrails` beside the skills plugin."""

import json
import unittest
from typing import Any

from guardrails_case import HOOKS, ROOT


def read(path: str) -> dict[str, Any]:
    data: dict[str, Any] = json.loads((ROOT / path).read_text(encoding="utf-8"))
    return data


class Layout(unittest.TestCase):
    def test_both_plugins_are_listed(self) -> None:
        plugins = read(".claude-plugin/marketplace.json")["plugins"]
        self.assertEqual(
            {plugin["name"]: plugin["source"] for plugin in plugins},
            {"ostendorf-cloud-skills": "./", "guardrails": "./plugins/guardrails"},
        )

    def test_the_skills_plugin_brings_no_hooks(self) -> None:
        self.assertFalse((ROOT / "hooks" / "hooks.json").exists())
        self.assertNotIn("hooks", read(".claude-plugin/plugin.json"))

    def test_hooks(self) -> None:
        entries = read("plugins/guardrails/hooks/hooks.json")["hooks"]["PreToolUse"]
        found = {}
        for entry in entries:
            (hook,) = entry["hooks"]
            self.assertEqual(hook["command"], "python3")
            (script,) = hook["args"]
            name = script.removeprefix("${CLAUDE_PLUGIN_ROOT}/hooks/")
            self.assertTrue((HOOKS / name).is_file(), name)
            found[name] = (entry["matcher"], hook["timeout"], hook["onFailure"])
        self.assertEqual(
            found,
            {
                "push_guard.py": ("Bash|Monitor", 10, "block"),
                "secret_guard.py": (
                    "Bash|Monitor|Read|Edit|Write|NotebookEdit",
                    20,
                    "block",
                ),
                "commit_guard.py": ("Bash|Monitor", 10, "continue"),
            },
        )

    def test_the_commit_rules_are_the_same_file(self) -> None:
        self.assertEqual(
            (HOOKS / "commit_msg.py").read_bytes(),
            (ROOT / "scripts" / "commit_msg.py").read_bytes(),
        )


if __name__ == "__main__":
    unittest.main()
