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
import tomllib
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


class SharedRules(unittest.TestCase):
    def shared(self, system: str) -> guardrails.Shared:
        return guardrails.shared_rules(system, "/home/someone")

    def test_only_the_rules_that_are_no_prefix_are_left_out(self) -> None:
        for system in SYSTEMS:
            permissions = rendered(system)["permissions"]
            for name, taken in (("deny", "forbidden"), ("ask", "ask")):
                with self.subTest(system=system, rules=name):
                    words = getattr(self.shared(system), taken)
                    left = [
                        rule
                        for rule in permissions[name]
                        if rule.startswith("Bash(") and not guardrails.prefixes([rule])
                    ]
                    bash = [rule for rule in permissions[name] if rule.startswith("Bash(")]
                    self.assertEqual(len(words), len(bash) - len(left))
                    for rule in left:
                        self.assertRegex(
                            rule,
                            r"^Bash\((kubectl .*get secret.*|security find-generic-password .*"
                            r"|env\)|printenv\)$)",
                        )

    def test_a_rule_with_an_inner_star_is_left_out(self) -> None:
        rules = ["Bash(a * b*)", "Bash(env)", "Read(~/x)", "Bash(tofu output*)", "Bash(bw get *)"]
        self.assertEqual(guardrails.prefixes(rules), [["tofu", "output"], ["bw", "get"]])

    def test_every_pattern_is_a_name_below_the_home_folder(self) -> None:
        for system in SYSTEMS:
            shared = self.shared(system)
            deny_read = rendered(system)["sandbox"]["filesystem"]["denyRead"]
            for path in deny_read:
                if "*" in path:
                    self.assertIn(path.removeprefix("~/**/"), shared.names)
                else:
                    self.assertIn(path, shared.closed)
            self.assertIn("fd00:ec2::254", shared.hosts)
        self.assertIn("/mnt/c/Users", self.shared("wsl2").closed)

    def test_no_allow_rule_and_no_excluded_command_is_taken_over(self) -> None:
        for system in SYSTEMS:
            data = rendered(system)
            unwanted = [
                rule[5:-1].removesuffix("*").split() for rule in data["permissions"]["allow"]
            ]
            unwanted += [c.removesuffix("*").split() for c in data["sandbox"]["excludedCommands"]]
            codex: Any = guardrails.render_codex(system, "/home/someone", "/f")
            antigravity: Any = guardrails.render_antigravity(system, "/home/someone", "/f")
            allow = antigravity["permissions"]["allow"]
            self.assertFalse([entry for entry in allow if entry.startswith("command(")])
            for words in unwanted:
                with self.subTest(system=system, words=words):
                    self.assertNotIn(words, codex["rules"]["forbidden"] + codex["rules"]["prompt"])
                    command = f"command({' '.join(words)})"
                    permissions = antigravity["permissions"]
                    self.assertNotIn(command, permissions["deny"] + permissions["ask"])

    def test_antigravity_allows_no_write_outside_the_shared_paths(self) -> None:
        # A command that can write the workspace can write .agents/hooks.json, which
        # Antigravity runs outside the sandbox.
        for system in SYSTEMS:
            with self.subTest(system=system):
                data: Any = guardrails.render_antigravity(system, "/home/someone", "/f")
                allow = data["permissions"]["allow"]
                writes = [entry for entry in allow if entry.startswith("write_file(")]
                self.assertTrue(writes)
                for entry in writes:
                    self.assertTrue(entry.startswith("write_file(/home/someone/"), entry)


class Toml(unittest.TestCase):
    def test_tomllib_reads_the_same_data(self) -> None:
        home = '/home/a "quoted" \\ name \x7f é'
        for system in SYSTEMS:
            with self.subTest(system=system):
                data: Any = guardrails.render_codex(system, home, "/f")
                self.assertEqual(tomllib.loads(guardrails.toml(data["config"])), data["config"])
                head, tables = guardrails.toml_parts(data["config"])
                self.assertEqual(tomllib.loads(head + tables), data["config"])
                self.assertNotIn("[", head)
                self.assertTrue(tables.startswith("["))

    def test_quoted_keys(self) -> None:
        data: guardrails.Json = {"t": {"~/**/.env": "deny", "*": "allow", "/a b": "deny", "e": {}}}
        text = guardrails.toml(data)
        for line in ('"~/**/.env" = "deny"', '"*" = "allow"', '"/a b" = "deny"', "[t.e]"):
            self.assertIn(line, text)
        self.assertEqual(tomllib.loads(text), data)

    def test_an_unsupported_type_raises(self) -> None:
        for value in (1.5, None, ["a"]):
            with self.subTest(value=value), self.assertRaises(guardrails.RefusedError):
                guardrails.toml({"a": value})

    def test_a_rule_that_is_no_list_of_words_is_refused(self) -> None:
        cases: tuple[guardrails.Json, ...] = (
            {"forbidden": ["a b"]},
            {"forbidden": [[]]},
            {"allow": [["a"]]},
        )
        for rules in cases:
            with self.subTest(rules=rules), self.assertRaises(guardrails.RefusedError):
                guardrails.codex_rules(rules)


class FolderCase(unittest.TestCase):
    """A configuration folder and calls of the script, without tests of its own."""

    program = "claude"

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
            # Claude Code is the default, so its tests give no option.
            options = [] if self.program == "claude" else ["--program", self.program]
            code = guardrails.main([*options, action, str(self.folder)])
        return code, output.getvalue()

    def read(self) -> dict[str, Any]:
        data: dict[str, Any] = json.loads(self.settings.read_text(encoding="utf-8"))
        return data

    def put(self, name: str, data: object) -> None:
        (self.folder / name).write_text(json.dumps(data), encoding="utf-8")


class Script(FolderCase):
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

    def test_a_single_value_can_be_taken_out(self) -> None:
        data = {"a": {"*": "allow", "b": "deny", "n": 1}}
        remove = {"a": {"*": "allow", "b": "allow", "n": True}}
        self.assertEqual(guardrails.take_out(data, remove), {"a": {"b": "deny", "n": 1}})

    def test_a_state_file_without_a_program_is_one_of_claude(self) -> None:
        self.put("settings.json", {"model": "x"})
        self.run_script("apply")
        state = json.loads((self.folder / "guardrails.state.json").read_text(encoding="utf-8"))
        del state["program"]
        self.put("guardrails.state.json", state)
        self.assertEqual(self.run_script("remove")[0], 0)
        self.assertEqual(self.read(), {"model": "x"})

    def test_a_state_file_of_another_program_is_refused(self) -> None:
        self.run_script("apply")
        for program in ("codex", "antigravity"):
            for action in ("apply", "check", "remove"):
                with self.subTest(program=program, action=action):
                    self.program = program
                    code, output = self.run_script(action)
                    self.assertEqual(code, 2)
                    self.assertIn("--program claude", output)

    def test_check(self) -> None:
        self.assertEqual(self.run_script("check", terminal=False)[0], 1)
        self.run_script("apply")
        before = sorted(path.name for path in self.folder.iterdir())
        code, output = self.run_script("check", terminal=False)
        self.assertEqual((code, output), (0, "active\n"))
        data = self.read()
        data["sandbox"]["enabled"] = False
        self.put("settings.json", data)
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("sandbox.enabled is not true", output)
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()), before)
        os.environ["WINDKRAFT_BRIEF_FILE"] = "/tmp/brief"  # noqa: S108 - only has to be set
        self.assertEqual(self.run_script("check")[0], 2)


class Antigravity(FolderCase):
    """The cases of Claude Code, on the settings file of Antigravity."""

    program = "antigravity"

    def prepare(self) -> None:
        self.settings = self.folder / "antigravity-cli" / "settings.json"
        self.settings.parent.mkdir(exist_ok=True)

    def test_apply_twice_and_remove_restores_the_folder(self) -> None:
        self.settings = self.folder / "antigravity-cli" / "settings.json"
        with mock.patch.object(guardrails, "version_of", return_value=(1, 6, 1)):
            output = self.run_script("apply")[1]
            self.assertIn(f"--gemini_dir={self.folder} plugin install https://", output)
            self.assertNotIn("or newer", output)
            data = self.read()
            self.assertIn("command(gh auth token)", data["permissions"]["deny"])
            self.assertIn(f"write_file({self.folder})", data["permissions"]["deny"])
            self.assertIn("command(tofu apply)", data["permissions"]["ask"])
            self.assertEqual(data["agentMode"], "")
            (self.folder / "config" / "plugins" / "guardrails").mkdir(parents=True)
            output = self.run_script("apply")[1]
        self.assertIn("nothing to change", output)
        self.assertNotIn("plugin install", output)
        shutil.rmtree(self.folder / "config")
        self.assertEqual(self.run_script("check")[0], 0)
        self.assertEqual(self.run_script("remove")[0], 0)
        self.assertEqual(list(self.folder.iterdir()), [])

    def test_other_keys_stay(self) -> None:
        self.prepare()
        before = {"modelProvider": "gemini", "permissions": {"deny": ["command(mine)"]}}
        self.settings.write_text(json.dumps(before), encoding="utf-8")
        self.run_script("apply")
        self.assertEqual(self.read()["modelProvider"], "gemini")
        self.assertEqual(self.read()["permissions"]["deny"][0], "command(mine)")
        self.run_script("remove")
        self.assertEqual(self.read(), before)

    def test_local_file(self) -> None:
        self.prepare()
        local = {
            "enableTerminalSandbox": False,
            "remove": {"permissions": {"allow": ["read_url(*)"]}},
        }
        self.put("guardrails.local.json", local)
        self.run_script("apply")
        self.assertIs(self.read()["enableTerminalSandbox"], False)
        self.assertNotIn("read_url(*)", self.read()["permissions"]["allow"])
        (self.folder / "guardrails.local.json").unlink()
        self.run_script("apply")
        self.assertIn("read_url(*)", self.read()["permissions"]["allow"])

    def test_no_writes_nothing(self) -> None:
        self.assertEqual(self.run_script("apply", answer="n")[0], 1)
        self.assertEqual(list(self.folder.iterdir()), [])


# Answers like `codex app-server` with what the test put into answer.json.
CODEX_STUB = """
import json, pathlib, sys
if sys.argv[1:] == ["--version"]:
    print("codex-cli 0.179.0")
    sys.exit()
for line in sys.stdin:
    message = json.loads(line)
    if message.get("id") == 1:
        print(json.dumps({"id": 1, "result": {}}), flush=True)
    if message.get("id") == 2:
        answer = pathlib.Path(__file__).with_name("answer.json").read_text()
        print(json.dumps({"id": 2, **json.loads(answer)}), flush=True)
"""


class Codex(FolderCase):
    program = "codex"

    def setUp(self) -> None:
        super().setUp()
        self.stubs = self.folder.parent / "stubs"
        self.home = self.folder.parent / "home"
        for path in (self.stubs, self.home):
            path.mkdir()
        stub = self.stubs / "codex"
        stub.write_text(f"#!{sys.executable}\n{CODEX_STUB}", encoding="utf-8")
        stub.chmod(0o755)
        environment = mock.patch.dict(os.environ, {"HOME": str(self.home), "PATH": str(self.stubs)})
        environment.start()
        self.addCleanup(environment.stop)
        self.config = self.folder / "config.toml"
        self.rules = self.folder / "rules" / "guardrails.rules"

    def wanted(self) -> dict[str, Any]:
        data: Any = guardrails.render_codex("linux", str(self.home), str(self.folder))
        return dict(data["config"])

    def answer(self, config: object = None, error: str = "") -> None:
        data = {"error": {"message": error}} if error else {"result": {"config": config}}
        (self.stubs / "answer.json").write_text(json.dumps(data), encoding="utf-8")

    def files(self) -> list[str]:
        return sorted(str(p.relative_to(self.folder)) for p in self.folder.rglob("*"))

    def test_a_missing_and_an_empty_config_are_written(self) -> None:
        for before in (None, "", "\n"):
            with self.subTest(before=before):
                if before is not None:
                    self.config.write_text(before, encoding="utf-8")
                code, output = self.run_script("apply")
                self.assertEqual(code, 0)
                self.assertIn('+default_permissions = "guardrails"', output)
                self.assertIn('+prefix_rule(pattern=["gh", "auth", "token"]', output)
                self.assertEqual(tomllib.loads(self.config.read_text()), self.wanted())
                self.assertIn(f"CODEX_HOME={self.folder} codex plugin add guardrails@", output)
                self.run_script("remove")

    def test_apply_twice_and_remove_restores_the_folder(self) -> None:
        self.run_script("apply")
        before = self.config.read_bytes()
        self.assertIn("nothing to change", self.run_script("apply")[1])
        self.assertEqual(self.config.read_bytes(), before)
        self.assertEqual(self.run_script("remove")[0], 0)
        self.assertEqual(self.files(), [])

    def test_the_local_file_updates_a_config_equal_to_the_state(self) -> None:
        self.run_script("apply")
        local = {
            "config": {"features": {"network_proxy": False}},
            "rules": {"forbidden": [["gh", "label"]]},
            "remove": {
                "config": {"permissions": {"guardrails": {"network": {"domains": {"*": "allow"}}}}},
                "rules": {"prompt": [["brew"]]},
            },
        }
        self.put("guardrails.local.json", local)
        self.assertEqual(self.run_script("apply")[0], 0)
        data = tomllib.loads(self.config.read_text())
        self.assertIs(data["features"]["network_proxy"], False)
        self.assertNotIn("*", data["permissions"]["guardrails"]["network"]["domains"])
        self.assertIn('["gh", "label"], decision="forbidden"', self.rules.read_text())
        self.assertNotIn('["brew"]', self.rules.read_text())

    def test_a_local_file_of_another_shape_is_refused(self) -> None:
        self.put("guardrails.local.json", {"sandbox_mode": "x"})
        code, output = self.run_script("apply")
        self.assertEqual(code, 2)
        self.assertIn("not sandbox_mode", output)

    def test_other_settings_stay_and_the_block_is_printed(self) -> None:
        before = b'model = "x"\n[plugins."guardrails@ostendorf-cloud-skills"]\nenabled = true\n'
        self.config.write_bytes(before)
        self.answer({"model": "x"})
        code, output = self.run_script("apply")
        self.assertEqual(code, 0)
        self.assertEqual(self.config.read_bytes(), before)
        self.assertIn("prefix_rule(", self.rules.read_text())
        head, tables = guardrails.toml_parts(self.wanted())
        self.assertIn(f"above the first table:\n\n{head}\n", output)
        self.assertIn(f"tables at the end:\n\n{tables}\n", output)
        self.assertIn("by hand", output)
        self.assertIn("--program codex check", output)
        self.assertNotIn("plugin add", output)
        code, output = self.run_script("remove")
        self.assertEqual(code, 0)
        self.assertEqual(self.config.read_bytes(), before)
        self.assertIn("take them out by hand", output)
        self.assertEqual(self.files(), ["config.toml"])

    def test_a_pasted_block_is_reported_as_active(self) -> None:
        self.config.write_text('model = "x"\n', encoding="utf-8")
        self.answer({"model": "x", **self.wanted()})
        output = self.run_script("apply")[1]
        self.assertIn("The settings are active.", output)
        self.assertNotIn("above the first table", output)

    def test_a_config_changed_after_apply_stays(self) -> None:
        self.run_script("apply")
        with self.config.open("a", encoding="utf-8") as file:
            file.write("[tui]\n")
        before = self.config.read_bytes()
        self.answer(self.wanted())
        self.run_script("apply")
        self.run_script("remove")
        self.assertEqual(self.config.read_bytes(), before)
        self.assertFalse(self.rules.exists())

    def test_another_answer_than_yes_writes_nothing(self) -> None:
        self.assertEqual(self.run_script("apply", answer="")[0], 1)
        self.assertEqual(self.files(), [])
        self.config.write_text('model = "x"\n', encoding="utf-8")
        self.assertEqual(self.run_script("apply", answer="no")[0], 1)
        self.assertEqual(self.files(), ["config.toml"])
        self.config.unlink()
        self.run_script("apply")
        before = self.files()
        self.assertEqual(self.run_script("remove", answer="n")[0], 1)
        self.assertEqual(self.files(), before)

    def test_a_folder_with_quotes(self) -> None:
        self.folder = self.folder.parent / 'it\'s "here"'
        self.folder.mkdir()
        self.config = self.folder / "config.toml"
        output = self.run_script("apply")[1]
        self.assertIn("CODEX_HOME='", output)
        self.answer(self.wanted())
        self.assertEqual(self.run_script("check")[0], 0)

    def test_check(self) -> None:
        self.run_script("apply")
        self.answer(self.wanted())
        self.assertEqual(self.run_script("check", terminal=False), (0, "active\n"))

        config = self.wanted()
        del config["permissions"]["guardrails"]["filesystem"]["~/.ssh"]
        self.answer(config)
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn('permissions.guardrails.filesystem.~/.ssh is not "deny"', output)

        self.answer({**self.wanted(), "sandbox_mode": "workspace-write"})
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("sandbox_mode is set", output)

        self.answer(self.wanted())
        self.rules.write_text("", encoding="utf-8")
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("does not hold the rules", output)

        self.answer(error="config.toml:3:2: duplicate key")
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("duplicate key", output)

    def test_check_without_codex(self) -> None:
        (self.stubs / "codex").unlink()
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("cannot be checked", output)

    def test_check_with_a_codex_that_ends_or_hangs(self) -> None:
        for body, message in (("echo broken >&2", "ended: broken"), ("sleep 60", "did not answer")):
            with self.subTest(body=body):
                (self.stubs / "codex").write_text(f"#!/bin/sh\nPATH=/usr/bin:/bin\n{body}\n")
                with mock.patch.object(guardrails, "CODEX_TIMEOUT", 1):
                    code, output = self.run_script("check")
                self.assertEqual(code, 1)
                self.assertIn(message, output)

    def test_an_old_codex_is_named(self) -> None:
        with mock.patch.object(guardrails, "version_of", return_value=(0, 100, 0)):
            self.assertIn("Codex 0.179.0 or newer", self.run_script("apply")[1])

    def test_the_account_folder_is_named(self) -> None:
        self.folder = self.home / ".codex"
        self.assertIn("This is ~/.codex", self.run_script("apply", answer="n")[1])


class Copilot(FolderCase):
    program = "copilot"

    def setUp(self) -> None:
        super().setUp()
        self.home = self.folder.parent / "home"
        self.stubs = self.folder.parent / "stubs"
        for path in (self.home, self.stubs):
            path.mkdir()
        environment = mock.patch.dict(os.environ, {"HOME": str(self.home), "PATH": str(self.stubs)})
        environment.start()
        self.addCleanup(environment.stop)
        (self.home / ".ssh").mkdir()
        (self.home / ".netrc").write_text("x\n", encoding="utf-8")

    def filesystem(self) -> dict[str, list[str]]:
        data: dict[str, list[str]] = self.read()["sandbox"]["userPolicy"]["filesystem"]
        return data

    def denied(self) -> list[str]:
        return self.filesystem()["deniedPaths"]

    def at_home(self, *names: str) -> list[str]:
        return [str(self.home / name) for name in names]

    def listing(self) -> list[str]:
        return sorted(str(p.relative_to(self.home)) for p in self.home.rglob("*"))

    def local(self, *denied: str, **other: object) -> None:
        filesystem = {"deniedPaths": list(denied)}
        self.put(
            "guardrails.local.json",
            {"sandbox": {"userPolicy": {"filesystem": filesystem}}, **other},
        )

    def test_the_fixed_values(self) -> None:
        self.run_script("apply")
        data = self.read()
        self.assertEqual(data["defaultPermissionMode"], "manual")
        self.assertIs(data["includeCoAuthoredBy"], False)
        self.assertEqual(data["permissions"], {"disableBypassPermissionsMode": "disable"})
        sandbox = data["sandbox"]
        self.assertEqual((sandbox["enabled"], sandbox["allowBypass"]), (True, True))
        self.assertEqual(sandbox["auth"], {"git": False, "gh": False})
        network = sandbox["userPolicy"]["network"]
        self.assertIs(network["allowOutbound"], True)
        self.assertIn("fd00:ec2::254", network["blockedHosts"])
        self.assertFalse([host for host in network["blockedHosts"] if "[" in host])

    def test_only_existing_paths_are_denied_and_nothing_is_created(self) -> None:
        before = self.listing()
        for system in SYSTEMS:
            with self.subTest(system=system):
                self.run_script("apply", system=system)
                self.assertEqual(self.denied(), self.at_home(".ssh", ".netrc"))
                for path in self.denied() + self.filesystem()["readwritePaths"]:
                    self.assertNotIn("*", path)
                    self.assertNotIn("~", path)
                self.assertIn(str(self.home / "go/pkg/sumdb"), self.filesystem()["readwritePaths"])
                self.run_script("remove", system=system)
        self.assertEqual(self.listing(), before)

    def test_paths_of_the_local_file(self) -> None:
        (self.home / "kept").mkdir()
        (self.home / "a$b").mkdir()
        (self.home / "x.key").write_text("x\n", encoding="utf-8")
        missing = ["~/gone", "~/*.key", str(self.home / "**" / ".env"), "relative", "$HOME/kept"]
        self.local("~/kept", str(self.home / "a$b"), "~/.netrc", *missing)
        output = self.run_script("apply")[1]
        self.assertEqual(self.denied(), self.at_home(".ssh", ".netrc", "kept", "a$$b"))
        for entry in missing:
            self.assertIn(f"without `*`: {entry}\n", output)
        self.assertEqual(output.count("left out of deniedPaths"), len(missing))
        self.assertIn("\nactive\n", self.run_script("check")[1])

    def test_remove_of_the_local_file_takes_both_forms_of_a_path(self) -> None:
        (self.home / ".aws").mkdir()
        for start in ("~", str(self.home)):
            with self.subTest(start=start):
                filesystem = {
                    "deniedPaths": [f"{start}/.aws"],
                    "readwritePaths": [f"{start}/go/pkg/mod"],
                }
                remove = {"sandbox": {"userPolicy": {"filesystem": filesystem}}}
                self.put("guardrails.local.json", {"remove": remove})
                self.run_script("apply")
                self.assertEqual(self.denied(), self.at_home(".ssh", ".netrc"))
                writable = self.filesystem()["readwritePaths"]
                self.assertNotIn(str(self.home / "go/pkg/mod"), writable)
                self.assertIn(str(self.home / "go/pkg/sumdb"), writable)
                self.assertEqual(self.run_script("check")[0], 0)
                self.run_script("remove")

    def test_a_path_of_the_local_file_wins_over_its_remove(self) -> None:
        remove = {"sandbox": {"userPolicy": {"filesystem": {"deniedPaths": ["~/.ssh"]}}}}
        self.local("~/.ssh", remove=remove)
        self.run_script("apply")
        self.assertIn(str(self.home / ".ssh"), self.denied())

    def test_a_home_folder_with_a_dollar(self) -> None:
        self.home = self.home.parent / "a$home"
        (self.home / ".ssh").mkdir(parents=True)
        with mock.patch.dict(os.environ, {"HOME": str(self.home)}):
            self.run_script("apply")
            self.assertEqual(self.denied(), [str(self.home / ".ssh").replace("$", "$$")])
            self.assertIn("active\n", self.run_script("check")[1])

    def test_a_path_that_appears_or_disappears(self) -> None:
        self.run_script("apply")
        (self.home / ".aws").mkdir()
        (self.home / ".netrc").unlink()
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn(f"deniedPaths lacks '{self.home / '.aws'}'", output)
        self.assertIn(f"deniedPaths has '{self.home / '.netrc'}', which is gone", output)
        self.assertIn("Run `apply` again.", output)
        self.run_script("apply")
        self.assertEqual(self.denied(), self.at_home(".ssh", ".aws"))
        code, output = self.run_script("check")
        self.assertEqual(code, 0, output)
        self.assertNotIn("apply` again", output)

    def test_only_a_gone_path(self) -> None:
        self.run_script("apply")
        (self.home / ".netrc").unlink()
        code, output = self.run_script("check")
        self.assertEqual(code, 1)
        self.assertIn("which is gone", output)
        self.assertIn("Run `apply` again.", output)

    def test_no_entry_of_the_allow_rules_and_the_excluded_commands(self) -> None:
        self.run_script("apply")
        text = self.settings.read_text(encoding="utf-8")
        common = TEMPLATE["common"]
        unwanted = common["permissions"]["allow"] + common["sandbox"]["excludedCommands"]
        for entry in unwanted:
            self.assertNotIn(entry, text)

    def test_the_cache_of_copilot_is_not_writable(self) -> None:
        caches = self.at_home(".cache/copilot", "Library/Caches/copilot")
        for cache in caches:
            Path(cache).mkdir(parents=True)
        for system in ("linux", "macos"):
            with self.subTest(system=system):
                self.run_script("apply", system=system)
                writable = [Path(path) for path in self.filesystem()["readwritePaths"]]
                self.assertIn(self.home / "go/pkg/mod", writable)
                for folder in map(Path, caches):
                    self.assertFalse({folder, *folder.parents} & set(writable))

    def test_other_keys_stay_and_remove_restores_the_file(self) -> None:
        own = str(self.home / "own")
        before = {
            "model": "x",
            "sandbox": {"enabled": False, "userPolicy": {"filesystem": {"deniedPaths": [own]}}},
        }
        self.put("settings.json", before)
        self.run_script("apply")
        self.assertEqual(self.read()["model"], "x")
        self.assertIn(own, self.denied())
        applied = self.settings.read_bytes()
        self.assertIn("nothing to change", self.run_script("apply")[1])
        self.assertEqual(self.settings.read_bytes(), applied)
        self.run_script("remove")
        self.assertEqual(self.read(), before)

    def test_the_state_of_another_program_is_refused(self) -> None:
        self.put("guardrails.state.json", {"program": "claude"})
        for action in ("apply", "check", "remove"):
            code, output = self.run_script(action)
            self.assertEqual(code, 2)
            self.assertIn("has the settings of claude", output)

    def test_a_list_of_another_shape_is_refused(self) -> None:
        self.put(
            "guardrails.local.json",
            {"sandbox": {"userPolicy": {"filesystem": {"deniedPaths": "~/x"}}}},
        )
        code, output = self.run_script("apply")
        self.assertEqual(code, 2)
        self.assertIn("is not a list of paths", output)

    def test_what_is_missing_and_that_it_is_untried(self) -> None:
        with mock.patch.object(guardrails, "version_of", return_value=(1, 0, 100)):
            output = self.run_script("apply")[1]
        for part in ("package bubblewrap", "package slirp4netns", "1.0.129 or newer"):
            self.assertIn(part, output)
        command = f"COPILOT_HOME={self.folder} copilot plugin"
        self.assertIn(f"{command} marketplace add ostendorf-cloud/skills", output)
        self.assertIn(f"{command} install guardrails@ostendorf-cloud-skills", output)
        for text in (output, self.run_script("check")[1]):
            self.assertEqual(text.count("Copilot is untried"), 1)
        self.assertNotIn("bubblewrap", self.run_script("apply", system="macos")[1])

    def test_the_account_folder_is_named(self) -> None:
        self.folder = self.home / ".copilot"
        self.assertIn("This is ~/.copilot", self.run_script("apply", answer="n")[1])


if __name__ == "__main__":
    unittest.main()
