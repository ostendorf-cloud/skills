# SPDX-License-Identifier: Apache-2.0
"""Tests of scripts/guardrails.py, which writes the settings of guardrails."""

import contextlib
import fnmatch
import io
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import guardrails  # noqa: E402 - after the path above

SYSTEMS = ("macos", "linux", "wsl2")
TEMPLATE = json.loads(guardrails.TEMPLATE.read_text(encoding="utf-8"))


def rendered(system: str) -> dict[str, Any]:
    result = guardrails.render(TEMPLATE, system, "/home/someone", "/home/someone/.claude-x")
    return guardrails.as_object(result)


class Template(unittest.TestCase):
    def test_three_systems(self) -> None:
        macos, linux, wsl2 = (rendered(system)["sandbox"] for system in SYSTEMS)
        for sandbox in (macos, linux, wsl2):
            self.assertIs(sandbox["enabled"], True)
            self.assertIs(sandbox["failIfUnavailable"], True)
            self.assertIs(sandbox["allowUnsandboxedCommands"], False)
        self.assertIn("go get *", macos["excludedCommands"])
        self.assertNotIn("go get *", linux["excludedCommands"])
        self.assertIn("/mnt/c/Users", wsl2["filesystem"]["denyRead"])
        self.assertNotIn("/mnt/c/Users", linux["filesystem"]["denyRead"])
        self.assertLess(set(linux["filesystem"]["denyRead"]), set(wsl2["filesystem"]["denyRead"]))

    def test_placeholders(self) -> None:
        data = rendered("linux")
        self.assertEqual(data["env"]["pnpm_config_store_dir"], "/home/someone/.cache/pnpm/store")
        self.assertIn("Edit(//home/someone/.claude-x/settings.json)", data["permissions"]["deny"])
        self.assertNotIn("{{", json.dumps(data))

    def test_no_allow_rule_matches_an_excluded_command(self) -> None:
        for system in SYSTEMS:
            data = rendered(system)
            for rule in data["permissions"]["allow"]:
                pattern = rule.removeprefix("Bash(").removesuffix(")")
                for excluded in data["sandbox"]["excludedCommands"]:
                    command = excluded.removesuffix(" *") + " x"
                    with self.subTest(system=system, rule=rule, excluded=excluded):
                        self.assertFalse(fnmatch.fnmatchcase(command, pattern))

    def test_no_pattern_starts_at_any_folder(self) -> None:
        for system in SYSTEMS:
            for path in rendered(system)["sandbox"]["filesystem"]["denyRead"]:
                self.assertFalse(path.startswith("**"), path)

    def test_private_keys_stay_closed(self) -> None:
        sandbox = rendered("linux")["sandbox"]
        for name in ("*.key", "*private-key*.pem", "id_rsa", "id_ed25519"):
            self.assertIn(f"~/**/{name}", sandbox["filesystem"]["denyRead"])
        hidden = [entry["path"] for entry in sandbox["credentials"]["files"]]
        self.assertLess({"~/.ssh", "~/.gnupg"}, set(hidden))

    def test_neutral(self) -> None:
        text = guardrails.TEMPLATE.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"ostendorf|simon|/home/\w|/Users/\w|~/Code", text, re.I))


class Merge(unittest.TestCase):
    def test_objects_lists_and_values(self) -> None:
        self.assertEqual(
            guardrails.merge({"a": {"b": [1], "c": 1}}, {"a": {"b": [1, 2], "c": 2}}),
            {"a": {"b": [1, 2], "c": 2}},
        )

    def test_remove_takes_entries_out_of_the_template(self) -> None:
        local: guardrails.Json = {
            "remove": {"permissions": {"ask": ["Bash(brew *)"]}},
            "model": "x",
        }
        result: dict[str, Any] = guardrails.as_object(guardrails.wanted(rendered("linux"), local))
        self.assertNotIn("Bash(brew *)", result["permissions"]["ask"])
        self.assertEqual(result["model"], "x")
        self.assertNotIn("remove", result)

    def test_systems(self) -> None:
        self.assertEqual(guardrails.detect_system("darwin", ""), "macos")
        self.assertEqual(guardrails.detect_system("linux", "Linux version 6.1"), "linux")
        self.assertEqual(guardrails.detect_system("linux", "5.15-Microsoft-standard"), "wsl2")
        with self.assertRaises(guardrails.RefusedError):
            guardrails.detect_system("win32", "")


class Script(unittest.TestCase):
    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve() / ".claude-x"
        self.folder.mkdir()
        self.settings = self.folder / "settings.json"
        patch = mock.patch.object(guardrails, "claude_version", return_value=(2, 1, 354))
        patch.start()
        self.addCleanup(patch.stop)
        environment = mock.patch.dict(os.environ, {"WINDKRAFT_BRIEF_FILE": ""})
        environment.start()
        self.addCleanup(environment.stop)

    def run_script(
        self, action: str, answer: str = "y", system: str = "linux", terminal: bool = True
    ) -> tuple[int, str]:
        output = io.StringIO()
        with (
            mock.patch.object(sys.stdin, "isatty", return_value=terminal),
            mock.patch.object(guardrails, "detect_system", return_value=system),
            mock.patch("builtins.input", return_value=answer),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(output),
        ):
            code = guardrails.main([action, str(self.folder)])
        return code, output.getvalue()

    def read(self) -> dict[str, Any]:
        data: dict[str, Any] = json.loads(self.settings.read_text(encoding="utf-8"))
        return data

    def put(self, name: str, data: object) -> None:
        (self.folder / name).write_text(json.dumps(data), encoding="utf-8")

    def test_second_run_changes_nothing(self) -> None:
        code, output = self.run_script("apply")
        self.assertEqual(code, 0)
        self.assertIn('+  "sandbox"', output)
        before = self.settings.read_bytes()
        code, output = self.run_script("apply")
        self.assertIn("nothing to change", output)
        self.assertEqual(self.settings.read_bytes(), before)

    def test_order_changed_by_a_person_is_no_change(self) -> None:
        self.run_script("apply")
        data = self.read()
        data["permissions"]["ask"].append("Bash(mine *)")
        self.put("settings.json", data)
        self.assertIn("nothing to change", self.run_script("apply")[1])

    def test_remove_on_an_empty_folder_restores_it(self) -> None:
        self.run_script("apply")
        self.run_script("apply")
        self.assertEqual(self.run_script("remove")[0], 0)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_other_keys_stay_and_remove_gives_the_same_data(self) -> None:
        for system in SYSTEMS:
            with self.subTest(system=system):
                before = {
                    "model": "x",
                    "env": {"A": "1"},
                    "sandbox": {"enabled": False, "excludedCommands": ["gh *", "mine *"]},
                    "permissions": {"defaultMode": "plan", "deny": [], "allow": ["Bash(rg *)"]},
                }
                self.put("settings.json", before)
                self.run_script("apply", system=system)
                applied = self.read()
                self.assertEqual(applied["model"], "x")
                self.assertEqual(applied["env"]["A"], "1")
                self.assertIs(applied["sandbox"]["enabled"], True)
                self.assertEqual(applied["sandbox"]["excludedCommands"][:2], ["gh *", "mine *"])
                self.run_script("remove", system=system)
                self.assertEqual(self.read(), before)
                self.assertFalse((self.folder / "guardrails.state.json").exists())

    def test_a_value_changed_by_hand_stays(self) -> None:
        self.run_script("apply")
        data = self.read()
        data["permissions"]["defaultMode"] = "plan"
        self.put("settings.json", data)
        output = self.run_script("remove")[1]
        self.assertIn("permissions.defaultMode was changed", output)
        self.assertEqual(self.read(), {"permissions": {"defaultMode": "plan"}})

    def test_local_file(self) -> None:
        local = {
            "sandbox": {"autoAllowBashIfSandboxed": False},
            "remove": {"sandbox": {"excludedCommands": ["gh *"]}},
        }
        self.put("guardrails.local.json", local)
        self.run_script("apply")
        self.assertIs(self.read()["sandbox"]["autoAllowBashIfSandboxed"], False)
        self.assertNotIn("gh *", self.read()["sandbox"]["excludedCommands"])
        (self.folder / "guardrails.local.json").unlink()
        self.run_script("apply")
        self.assertIs(self.read()["sandbox"]["autoAllowBashIfSandboxed"], True)
        self.assertIn("gh *", self.read()["sandbox"]["excludedCommands"])
        self.put("guardrails.local.json", local)
        self.run_script("apply")
        self.run_script("remove")
        self.assertEqual([path.name for path in self.folder.iterdir()], ["guardrails.local.json"])

    def test_no_writes_nothing(self) -> None:
        code, _ = self.run_script("apply", answer="")
        self.assertEqual(code, 1)
        self.assertEqual(list(self.folder.iterdir()), [])
        self.run_script("apply")
        before = self.settings.read_bytes()
        self.assertEqual(self.run_script("remove", answer="n")[0], 1)
        self.assertEqual(self.settings.read_bytes(), before)
        self.assertTrue((self.folder / "guardrails.state.json").exists())

    def test_symlink_and_mode_are_kept(self) -> None:
        real = self.folder / "real.json"
        real.write_text("{}", encoding="utf-8")
        real.chmod(0o640)
        self.settings.symlink_to(real)
        self.run_script("apply")
        self.assertTrue(self.settings.is_symlink())
        self.assertEqual(real.stat().st_mode & 0o777, 0o640)
        self.assertIn("sandbox", self.read())

    def test_refusals(self) -> None:
        os.environ["WINDKRAFT_BRIEF_FILE"] = "/tmp/brief"  # noqa: S108 - only has to be set
        self.assertEqual(self.run_script("apply")[0], 2)
        os.environ["WINDKRAFT_BRIEF_FILE"] = ""
        self.assertEqual(self.run_script("apply", terminal=False)[0], 2)
        with self.assertRaises(guardrails.RefusedError):
            guardrails.refuse_run({}, True, "nt")
        guardrails.refuse_run({"WINDKRAFT_TOKEN": "x", "WINDKRAFT_SERVER": "y"}, True, "posix")
        self.settings.write_text("{,", encoding="utf-8")
        code, output = self.run_script("apply")
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", output)

    def test_what_is_still_missing(self) -> None:
        with mock.patch.object(shutil, "which", return_value=None):
            output = self.run_script("apply")[1]
        for part in ("bubblewrap", "socat", "claude plugin install guardrails@"):
            self.assertIn(part, output)
        data = self.read()
        data["enabledPlugins"] = {guardrails.PLUGIN: True}
        self.put("settings.json", data)
        with mock.patch.object(guardrails, "claude_version", return_value=(2, 1, 0)):
            output = self.run_script("apply", system="macos")[1]
        self.assertIn("2.1.345 or newer", output)
        self.assertNotIn("plugin install", output)

    def test_the_printed_commands_quote_the_folder(self) -> None:
        self.folder = self.folder.parent / "with space"
        self.folder.mkdir()
        self.settings = self.folder / "settings.json"
        output = self.run_script("apply")[1]
        self.assertIn(f"CLAUDE_CONFIG_DIR='{self.folder}' claude plugin install", output)

    def test_a_failed_write_of_the_settings_can_be_removed(self) -> None:
        self.put("settings.json", {"model": "x"})
        write = guardrails.write

        def fail_on_settings(path: Path, text: str) -> None:
            if path.name == "settings.json":
                raise OSError("disk full")
            write(path, text)

        with mock.patch.object(guardrails, "write", fail_on_settings):
            self.assertEqual(self.run_script("apply")[0], 2)
        self.assertTrue((self.folder / "guardrails.state.json").exists())
        self.assertEqual(self.run_script("remove")[0], 0)
        self.assertEqual(self.read(), {"model": "x"})

    def test_the_account_folder_is_named(self) -> None:
        with mock.patch.object(Path, "home", return_value=self.folder.parent):
            self.folder = self.folder.parent / ".claude"
            output = self.run_script("apply", answer="n")[1]
        self.assertIn("every session on this account", output)


if __name__ == "__main__":
    unittest.main()
