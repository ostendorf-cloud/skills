# SPDX-License-Identifier: Apache-2.0
"""Tests of the layout of the plugin `guardrails` beside the skills plugin."""

import json
import re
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

    def test_hooks_of_codex_and_antigravity(self) -> None:
        for path, program, group, shell, files, script_path in (
            (
                "hooks/codex.json",
                "codex",
                "hooks",
                "^Bash$",
                "^(Bash|apply_patch)$",
                '"$PLUGIN_ROOT/hooks/{}"',
            ),
            (
                "hooks.json",
                "antigravity",
                "guardrails",
                "^run_command$",
                "^(run_command|read_file|write_file|edit_file)$",
                "hooks/{}",
            ),
        ):
            data = read(f"plugins/guardrails/{path}")
            self.assertEqual(list(data), [group])
            found = {}
            for entry in data[group]["PreToolUse"]:
                (hook,) = entry["hooks"]
                command, _, failure = hook["command"].partition(" || ")
                (name,) = re.findall(r"\w+_guard\.py", command)
                self.assertTrue((HOOKS / name).is_file(), name)
                self.assertEqual(command, f"python3 {script_path.format(name)} {program}")
                # Python exits with 2 for a missing script, and Codex reads 2 as a denial.
                blocks = "the hook failed, so the call is blocked." in failure
                if not blocks:
                    self.assertEqual(failure, "exit 1" if program == "codex" else "")
                found[name] = (entry["matcher"], hook["timeout"], blocks)
            self.assertEqual(
                found,
                {
                    "push_guard.py": (shell, 10, True),
                    "secret_guard.py": (files, 20, True),
                    "commit_guard.py": (shell, 10, False),
                },
                program,
            )

    def test_hooks_of_copilot(self) -> None:
        data = read("plugins/guardrails/hooks/copilot.json")
        self.assertEqual((data["version"], list(data["hooks"])), (1, ["PreToolUse"]))
        found = {}
        for hook in data["hooks"]["PreToolUse"]:
            self.assertEqual(hook["type"], "command")
            command, _, failure = hook["command"].partition(" || ")
            (name,) = re.findall(r"\w+_guard\.py", command)
            self.assertTrue((HOOKS / name).is_file(), name)
            self.assertEqual(command, f'python3 "$PLUGIN_ROOT/hooks/{name}" copilot')
            found[name] = (hook["matcher"], hook["timeoutSec"], failure)
        self.assertEqual(
            found,
            {
                # Copilot denies the call for every exit code but 0.
                "push_guard.py": ("Bash", 10, ""),
                "secret_guard.py": ("Bash|Read|Edit|Write", 20, ""),
                "commit_guard.py": ("Bash", 10, "true"),
            },
        )

    def test_the_manifests_agree(self) -> None:
        folder = "plugins/guardrails"
        claude = read(f"{folder}/.claude-plugin/plugin.json")
        codex = read(f"{folder}/.codex-plugin/plugin.json")
        self.assertEqual(codex.pop("hooks"), "./hooks/codex.json")
        self.assertEqual(codex, claude)
        self.assertEqual(read(f"{folder}/.antigravity-plugin/plugin.json"), claude)
        copilot = read(f"{folder}/.plugin/plugin.json")
        self.assertEqual(copilot.pop("hooks"), "./hooks/copilot.json")
        self.assertEqual(copilot, claude)

    def test_the_commit_rules_are_the_same_file(self) -> None:
        self.assertEqual(
            (HOOKS / "commit_msg.py").read_bytes(),
            (ROOT / "scripts" / "commit_msg.py").read_bytes(),
        )


if __name__ == "__main__":
    unittest.main()
