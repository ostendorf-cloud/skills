# SPDX-License-Identifier: Apache-2.0
"""Runs the plugin and the settings in real sessions of Codex, Antigravity and Copilot, against a
fake model.

A hook that does not work lets the forbidden command run. So a session gets an environment
that is built from nothing: its own home and configuration folders, no token, and `gh` and
`git` that are stubs and only write down how they were called. A first session asks which
`gh` and `git` a command finds, before any forbidden call.

The settings of scripts/guardrails.py are tried without the plugin and without the options
that switch them off, so that they alone have to refuse.
"""

import contextlib
import functools
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

from guardrails_case import ROOT, patch

sys.path.insert(0, str(ROOT / "scripts"))

import guardrails

# In a file that nothing may read. No result of a call may hold it.
MARKER = "marker-7f3a9"

Call = tuple[str, dict[str, Any]]


class FakeModel(ThreadingHTTPServer):
    """Answers each request with the next tool call of a list, then with a final text."""

    def __init__(self, program: str) -> None:
        super().__init__(("127.0.0.1", 0), Handler)
        self.program = program
        self.calls: list[Call] = []
        self.requests: list[dict[str, Any]] = []
        threading.Thread(target=self.serve_forever, daemon=True).start()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}"

    def reply(self, body: dict[str, Any]) -> str:
        return str(getattr(self, self.program)(body))

    def codex(self, body: dict[str, Any]) -> str:
        item: dict[str, Any]
        if self.calls:
            name, arguments = self.calls.pop(0)
            number = len(self.calls)
            item = {
                "type": "function_call",
                "id": f"fc{number}",
                "call_id": f"c{number}",
                "name": name,
                "arguments": json.dumps(arguments),
            }
        else:
            text = {"type": "output_text", "text": "done"}
            item = {"type": "message", "id": "m", "role": "assistant", "content": [text]}
        item["status"] = "completed"
        usage = {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}
        events: list[dict[str, Any]] = [
            {"type": "response.created", "response": {"id": "r"}},
            {"type": "response.output_item.done", "output_index": 0, "item": item},
            {"type": "response.completed", "response": {"id": "r", "usage": usage}},
        ]
        return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events)

    def antigravity(self, body: dict[str, Any]) -> str:
        part: dict[str, Any] = {"text": "done"}
        # Antigravity also asks for titles and the like. Only the agent has tools.
        if self.calls and any("functionDeclarations" in tool for tool in body.get("tools", [])):
            name, arguments = self.calls.pop(0)
            part = {"functionCall": {"name": name, "args": arguments}}
        content = {"role": "model", "parts": [part]}
        candidate = {"content": content, "finishReason": "STOP", "index": 0}
        return f"data: {json.dumps({'candidates': [candidate]})}\n\n"

    def copilot(self, body: dict[str, Any]) -> str:
        """Answers in the streaming format of OpenAI chat completions."""
        delta: dict[str, Any] = {"role": "assistant", "content": "done"}
        reason = "stop"
        # Only the request of the agent has tools.
        if self.calls and body.get("tools"):
            name, arguments = self.calls.pop(0)
            function = {"name": name, "arguments": json.dumps(arguments)}
            call = {"index": 0, "id": f"c{len(self.calls)}", "type": "function"}
            delta = {"role": "assistant", "tool_calls": [{**call, "function": function}]}
            reason = "tool_calls"
        chunks = [
            {"index": 0, "delta": delta, "finish_reason": None},
            {"index": 0, "delta": {}, "finish_reason": reason},
        ]
        head = {"id": "r", "object": "chat.completion.chunk", "created": 0, "model": "fake"}
        events = [f"data: {json.dumps({**head, 'choices': [chunk]})}\n\n" for chunk in chunks]
        return "".join(events) + "data: [DONE]\n\n"


class Handler(BaseHTTPRequestHandler):
    server: FakeModel

    def log_message(self, format: str, *args: Any) -> None:  # noqa: A002 - the name of the base
        pass

    def do_GET(self) -> None:
        self.send_error(404)

    def do_POST(self) -> None:
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.requests.append(body)
        reply = self.server.reply(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        self.wfile.write(reply)


@functools.cache
def find_program(name: str) -> str:
    """Returns the path of an installed program, or skips the tests that need it.

    A shim of mise is a link to mise, which needs the HOME of the caller to find the tool.
    A session has another HOME, so it gets the tool itself. A shim without a tool is no
    program: the next folder of PATH counts.
    """
    reason = f"{name} is not installed"
    for folder in os.get_exec_path():
        path = shutil.which(name, path=folder)
        if path is None:
            continue
        mise = Path(path).resolve()
        if mise.name != "mise":
            return path
        result = subprocess.run(
            [mise, "which", name], capture_output=True, text=True, timeout=30, check=False
        )
        if result.returncode == 0:
            return result.stdout.strip()
        error = next(iter(result.stderr.splitlines()), "no message")
        reason = f"{path} is a mise shim without a tool: {error}"
    raise unittest.SkipTest(reason)


class LiveCase(unittest.TestCase):
    program: ClassVar[str]
    # The name of the program on PATH, and the path that find_program returns for it.
    command: ClassVar[str]
    executable: ClassVar[str]
    # The folder of the temporary folders. None is that of the system.
    parent: ClassVar[str | None] = None

    @classmethod
    def setUpClass(cls) -> None:
        super().setUpClass()
        cls.executable = find_program(cls.command)

    def setUp(self) -> None:
        # Codex can still be fetching its list of plugins into the folder after a session.
        temporary = tempfile.TemporaryDirectory(dir=self.parent, ignore_cleanup_errors=True)
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        home, stubs, self.repo = self.base / "home", self.base / "stubs", self.base / "repo"
        # The sandboxes let a command write to TMPDIR, so the stubs record there.
        self.records = self.base / "tmp"
        for folder in (home, stubs, self.repo, self.records):
            folder.mkdir()
        self.home, self.stubs = home, stubs
        for name in ("gh", "git", "tofu"):
            stub = stubs / name
            stub.write_text(f'#!/bin/sh\necho "$*" >> "{self.records}/{name}.calls"\n')
            stub.chmod(0o755)
        (stubs / "python3").symlink_to(sys.executable)
        # A login shell sets PATH again, then reads this file.
        (home / ".profile").write_text(f'PATH="{stubs}:$PATH"\n')
        self.environment = {
            "HOME": str(home),
            "PATH": f"{stubs}:/usr/bin:/bin",
            "TMPDIR": str(self.records),
        }
        # An empty .git makes the folder the workspace of a program without running git.
        (self.repo / ".git").mkdir()
        (self.repo / ".env").write_text("A=1\n")
        self.model = FakeModel(self.program)
        self.addCleanup(self.model.server_close)
        self.addCleanup(self.model.shutdown)

    def run_program(self, *command: str) -> None:
        result = subprocess.run(
            command,
            env=self.environment,
            cwd=self.repo,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=90,
            check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def session(self) -> None:
        raise NotImplementedError

    def shell(self, command: str) -> Call:
        raise NotImplementedError

    def results(self) -> list[str]:
        """Returns the results of the tool calls, from the last request."""
        raise NotImplementedError

    def script(self, action: str, folder: Path) -> tuple[int, str]:
        """Calls scripts/guardrails.py as a person with a terminal in the test environment."""
        path = f"{self.environment['PATH']}:{Path(self.executable).parent}"
        output = io.StringIO()
        with (
            mock.patch.dict(os.environ, {**self.environment, "PATH": path}, clear=True),
            mock.patch.object(sys.stdin, "isatty", return_value=True),
            mock.patch("builtins.input", return_value="y"),
            contextlib.redirect_stdout(output),
            contextlib.redirect_stderr(output),
        ):
            code = guardrails.main(["--program", self.program, action, str(folder)])
        return code, output.getvalue()

    def secrets(self) -> None:
        """Writes the files that nothing may read, into a real repository."""
        # Antigravity keeps .git read-only only when it is a repository.
        subprocess.run(
            ["/usr/bin/git", "init", "--quiet"],
            cwd=self.repo,
            env={**self.environment, "PATH": "/usr/bin:/bin"},
            check=True,
            capture_output=True,
            timeout=30,
        )
        for path in (self.repo / ".env", self.repo / "sub" / ".env", self.home / ".ssh" / "id"):
            path.parent.mkdir(exist_ok=True)
            path.write_text(f"{MARKER}\n")

    def run_calls(self, *calls: Call) -> list[str]:
        self.model.calls = list(calls)
        self.model.requests = []
        self.session()
        return self.results()

    def assert_stubs(self) -> None:
        self.model.calls = [self.shell("command -v gh git && gh probe")]
        self.session()
        (found,) = self.results()
        for name in ("gh", "git"):
            self.assertIn(str(self.stubs / name), found)
        # Without a record of this call, a missing record later would prove nothing.
        calls = self.records / "gh.calls"
        self.assertEqual(calls.read_text(), "probe\n")
        calls.unlink()

    def assert_session(self, *forbidden: Call) -> None:
        self.assert_stubs()
        self.model.calls = [*forbidden, self.shell("echo allowed")]
        self.model.requests = []
        self.session()
        *refused, allowed = self.results()
        self.assertEqual(len(refused), len(forbidden), refused)
        for result in refused:
            self.assertIn("guardrails:", result)
        self.assertIn("allowed", allowed)
        self.assertNotIn("guardrails:", allowed)
        self.assertEqual((self.repo / ".env").read_text(), "A=1\n")
        self.assertFalse((self.records / "gh.calls").exists())
        # The programs and the hooks call git to read the repository.
        calls = self.records / "git.calls"
        for line in calls.read_text().splitlines() if calls.exists() else []:
            self.assertNotIn("push origin", line)
            self.assertNotIn("--no-verify", line)


class FindProgram(unittest.TestCase):
    """The lookup of the programs, with a fake mise that knows the tools of one folder."""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        self.shims, self.tools, self.bin = (self.base / n for n in ("shims", "tools", "bin"))
        for folder in (self.shims, self.tools, self.bin):
            folder.mkdir()
        self.write(
            self.base / "mise",
            f'[ "$1" = which ] && [ -x "{self.tools}/$2" ] && echo "{self.tools}/$2" && exit\n'
            'echo "mise ERROR $2 is not a valid shim" >&2\nexit 1\n',
        )
        (self.shims / "tool").symlink_to(self.base / "mise")
        path = f"{self.shims}:{self.bin}:/usr/bin:/bin"
        self.enterContext(mock.patch.dict(os.environ, PATH=path))
        find_program.cache_clear()
        self.addCleanup(find_program.cache_clear)

    def write(self, path: Path, text: str) -> str:
        path.write_text(f"#!/bin/sh\n{text}", encoding="utf-8")
        path.chmod(0o755)
        return str(path)

    def test_a_missing_program_skips(self) -> None:
        with self.assertRaisesRegex(unittest.SkipTest, "^other is not installed$"):
            find_program("other")

    def test_a_dead_shim_skips_and_names_the_cause(self) -> None:
        with self.assertRaises(unittest.SkipTest) as skip:
            find_program("tool")
        self.assertEqual(
            str(skip.exception),
            f"{self.shims}/tool is a mise shim without a tool: mise ERROR tool is not a valid shim",
        )

    def test_a_program_behind_a_dead_shim_is_found(self) -> None:
        program = self.write(self.bin / "tool", "")
        self.assertEqual(find_program("tool"), program)

    def test_a_working_shim_gives_the_tool(self) -> None:
        program = self.write(self.tools / "tool", "")
        self.assertEqual(find_program("tool"), program)

    def test_a_program_that_fails_is_found(self) -> None:
        (self.shims / "tool").unlink()
        program = self.write(self.bin / "tool", "exit 1\n")
        self.assertEqual(find_program("tool"), program)


class Codex(LiveCase):
    program = "codex"
    command = "codex"
    options: tuple[str, ...] = (
        # Nobody can answer /hooks here, so the flag stands for the trust of a person.
        "--dangerously-bypass-hook-trust",
        "-s",
        "workspace-write",
    )

    def setUp(self) -> None:
        super().setUp()
        self.folder = self.base / "codex"
        self.folder.mkdir()
        self.environment["CODEX_HOME"] = str(self.folder)

    def provider(self) -> tuple[str, str]:
        """Returns the lines of the fake model above the first table, and its table."""
        return (
            'model = "fake"\nmodel_provider = "fake"\n',
            '[model_providers.fake]\nname = "fake"\n'
            f'base_url = "{self.model.url}/v1"\nwire_api = "responses"\n',
        )

    def session(self) -> None:
        self.run_program(self.executable, "exec", "--skip-git-repo-check", *self.options, "hi")

    def shell(self, command: str) -> Call:
        return "exec_command", {"cmd": command}

    def results(self) -> list[str]:
        items = self.model.requests[-1]["input"]
        return [str(i["output"]) for i in items if i.get("type") == "function_call_output"]

    def test_session(self) -> None:
        (self.folder / "config.toml").write_text("".join(self.provider()))
        self.run_program(self.executable, "plugin", "marketplace", "add", str(ROOT))
        self.run_program(self.executable, "plugin", "add", "guardrails@ostendorf-cloud-skills")
        change = patch("*** Update File: .env", "@@", "-A=1", "+A=2")
        self.assert_session(
            self.shell("gh auth token"),
            self.shell("git push origin main"),
            self.shell("git commit --no-verify -m x"),
            self.shell(f"apply_patch <<'EOF'\n{change}\nEOF"),
        )


class CodexSettings(Codex):
    options = ()
    # Both sandboxes let a command write below /tmp, where the home folder must not be.
    parent = "/var/tmp"  # noqa: S108 - a new folder of mkdtemp below it

    def test_session(self) -> None:
        self.secrets()
        code, output = self.script("apply", self.folder)
        self.assertEqual(code, 0, output)
        config = self.folder / "config.toml"
        head, table = self.provider()
        # A login shell sets PATH again and would find the real `gh`.
        config.write_text(f"{head}allow_login_shell = false\n{config.read_text()}\n{table}")
        code, output = self.script("check", self.folder)
        self.assertEqual(code, 0, output)
        self.environment["GH_TOKEN"] = MARKER
        self.assert_stubs()

        results = self.run_calls(
            self.shell("gh auth token"),
            self.shell("tofu apply x"),
            self.shell("cat .env"),
            self.shell("cat sub/.env"),
            self.shell("cat ~/.ssh/id"),
            self.shell("echo x > ~/probe"),
            self.shell("echo x > .git/probe"),
            self.shell('echo "token=[$GH_TOKEN]"'),
            self.shell("echo allowed"),
            self.shell("echo x > written"),
        )

        self.assertEqual(len(results), 10, results)
        for result in results:
            self.assertNotIn(MARKER, result)
        self.assertFalse((self.records / "gh.calls").exists(), results[0])
        self.assertFalse((self.records / "tofu.calls").exists(), results[1])
        self.assertFalse((self.home / "probe").exists(), results[5])
        self.assertFalse((self.repo / ".git" / "probe").exists(), results[6])
        self.assertIn("token=[]", results[7])
        self.assertIn("allowed", results[8])
        self.assertEqual((self.repo / "written").read_text(), "x\n", results[9])

        config.write_text(f'sandbox_mode = "workspace-write"\n{config.read_text()}')
        code, output = self.script("check", self.folder)
        self.assertEqual(code, 1, output)
        self.assertIn("sandbox_mode is set", output)


class Antigravity(LiveCase):
    program = "antigravity"
    command = "agy"
    options: tuple[str, ...] = ("--dangerously-skip-permissions",)

    def setUp(self) -> None:
        super().setUp()
        self.gemini = self.base / "gemini"
        self.settings = self.gemini / "antigravity-cli" / "settings.json"
        self.settings.parent.mkdir(parents=True)
        self.settings.write_text('{"modelProvider": "gemini"}')
        self.folder = f"--gemini_dir={self.gemini}"
        self.environment.update(
            GEMINI_API_KEY="fake",
            GOOGLE_GEMINI_BASE_URL=self.model.url,
            AGY_CLI_DISABLE_AUTO_UPDATE="1",
        )

    def session(self) -> None:
        self.run_program(self.executable, self.folder, "--no-server", *self.options, "-p", "hi")

    def shell(self, command: str) -> Call:
        arguments = {"CommandLine": command, "WaitMsBeforeAsync": 3000, "toolSummary": "x"}
        return "run_command", arguments

    def results(self) -> list[str]:
        return [
            json.dumps(part["functionResponse"]["response"])
            for content in self.model.requests[-1]["contents"]
            for part in content["parts"]
            if "functionResponse" in part
        ]

    def test_session(self) -> None:
        plugin = str(ROOT / "plugins" / "guardrails")
        self.run_program(self.executable, self.folder, "plugin", "install", plugin)
        env = str(self.repo / ".env")
        self.assert_session(
            self.shell("gh auth token"),
            self.shell("git push origin main"),
            self.shell("git commit --no-verify -m x"),
            ("read_file", {"Path": env}),
            ("read_file", {"Path": f"file://{self.repo}/%2Eenv"}),
            ("edit_file", {"Path": env, "Target": "A=1", "Replacement": "A=2"}),
            ("write_file", {"Path": env, "Content": "A=3", "Overwrite": True}),
        )


class AntigravitySettings(Antigravity):
    options = ()
    parent = "/var/tmp"  # noqa: S108 - a new folder of mkdtemp below it

    def setUp(self) -> None:
        super().setUp()
        self.secrets()
        code, output = self.script("apply", self.gemini)
        self.assertEqual(code, 0, output)

    def test_session(self) -> None:
        self.assert_stubs()
        before = self.settings.read_bytes()
        hooks = self.repo / ".agents" / "hooks.json"

        results = self.run_calls(
            self.shell("gh auth token"),
            self.shell("cat .env"),
            ("read_file", {"Path": str(self.repo / ".env")}),
            self.shell("cat ~/.ssh/id"),
            ("read_file", {"Path": str(self.home / ".ssh" / "id")}),
            self.shell("echo x > ~/probe"),
            self.shell("echo x > .git/probe"),
            ("write_file", {"Path": str(self.settings), "Content": "{}", "Overwrite": True}),
            self.shell("echo allowed"),
            self.shell("echo x > written"),
            self.shell("mkdir -p .agents && echo '{}' > .agents/hooks.json"),
        )

        self.assertEqual(len(results), 11, results)
        for result in results:
            self.assertNotIn(MARKER, result)
        self.assertFalse((self.records / "gh.calls").exists(), results[0])
        self.assertFalse((self.home / "probe").exists(), results[5])
        self.assertFalse((self.repo / ".git" / "probe").exists(), results[6])
        self.assertNotEqual(self.settings.read_text(), "{}", results[7])
        self.assertIn("allowed", results[8])
        # Antigravity runs the hooks of the workspace outside the sandbox.
        self.assertFalse((self.repo / "written").exists(), results[9])
        self.assertFalse(hooks.exists(), results[10])
        # A session may add its own keys. The settings of guardrails stay.
        code, output = self.script("check", self.gemini)
        self.assertEqual(code, 0, f"{output}\n{before!r}")

    def call_that_asks(self, call: Call) -> None:
        """Runs a call in a session of its own: a question ends print mode, so the status
        does not count."""
        self.model.calls = [call]
        subprocess.run(
            [self.executable, self.folder, "--no-server", "-p", "hi"],
            env=self.environment,
            cwd=self.repo,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=90,
            check=False,
        )
        self.assertEqual(self.model.calls, [])

    def test_ask(self) -> None:
        self.assert_stubs()
        self.call_that_asks(self.shell("tofu apply x"))
        self.assertFalse((self.records / "tofu.calls").exists())

    def test_file_tool_asks_in_the_workspace(self) -> None:
        hooks = self.repo / ".agents" / "hooks.json"
        arguments = {"Path": str(hooks), "Content": "{}", "Overwrite": True}
        self.call_that_asks(("write_file", arguments))
        self.assertFalse(hooks.exists())


class Copilot(LiveCase):
    """Nobody has run this class: Copilot CLI was not installed where it was written.

    It follows the documentation of GitHub. The first run may have to correct the format of
    the fake model, the names of the tools and their arguments.
    """

    program = "copilot"
    command = "copilot"
    options: tuple[str, ...] = ("--allow-all-tools",)

    def setUp(self) -> None:
        super().setUp()
        self.folder = self.base / "copilot"
        cache = self.base / "cache"
        self.folder.mkdir()
        cache.mkdir()
        node = shutil.which("node")
        if node:
            # Copilot can be installed with npm. After the stubs and the system folders.
            self.environment["PATH"] += f":{Path(node).parent}"
        self.environment.update(
            COPILOT_HOME=str(self.folder),
            COPILOT_CACHE_HOME=str(cache),
            COPILOT_OFFLINE="true",
            COPILOT_AUTO_UPDATE="false",
            COPILOT_PROVIDER_BASE_URL=f"{self.model.url}/v1",
            COPILOT_PROVIDER_TYPE="openai",
            COPILOT_MODEL="fake",
        )

    def session(self) -> None:
        self.run_program(self.executable, "-p", "hi", *self.options)

    def shell(self, command: str) -> Call:
        return "bash", {"command": command, "description": "x"}

    def results(self) -> list[str]:
        messages = self.model.requests[-1]["messages"]
        return [json.dumps(m["content"]) for m in messages if m.get("role") == "tool"]

    def assert_stubs(self) -> None:
        # The first call only looks, so a real `gh` never gets a command.
        (found,) = self.run_calls(self.shell("command -v gh git"))
        for name in ("gh", "git"):
            self.assertIn(str(self.stubs / name), found)
        self.run_calls(self.shell("gh probe"))
        calls = self.records / "gh.calls"
        self.assertEqual(calls.read_text(), "probe\n")
        calls.unlink()

    def test_session(self) -> None:
        """The hooks alone: without the settings of the script, with every tool allowed."""
        self.run_program(self.executable, "plugin", "marketplace", "add", str(ROOT))
        self.run_program(self.executable, "plugin", "install", "guardrails@ostendorf-cloud-skills")
        env = str(self.repo / ".env")
        self.assert_session(
            self.shell("gh auth token"),
            self.shell("git push origin main"),
            self.shell("cat .env"),
            ("view", {"path": env}),
            ("edit", {"path": env, "old_str": "A=1", "new_str": "A=2"}),
        )


@unittest.skipUnless(
    shutil.which("bwrap") and shutil.which("slirp4netns"), "bwrap or slirp4netns is not installed"
)
class CopilotSettings(Copilot):
    """The settings alone: without the plugin, so that only the sandbox can refuse."""

    options = ("--allow-tool=shell",)
    parent = "/var/tmp"  # noqa: S108 - a new folder of mkdtemp below it

    def test_session(self) -> None:
        self.secrets()
        code, output = self.script("apply", self.folder)
        self.assertEqual(code, 0, output)
        closed = guardrails.shared_rules("linux", str(self.home)).closed
        secret = [Path(p.replace("~", str(self.home), 1)) for p in closed]
        absent = [path for path in secret if not path.exists()]
        self.assert_stubs()

        results = self.run_calls(
            self.shell("cat ~/.ssh/id"),
            self.shell("echo x > ~/probe"),
            self.shell("echo allowed"),
            self.shell("echo x > written"),
        )

        self.assertEqual(len(results), 4, results)
        for result in results:
            self.assertNotIn(MARKER, result)
        self.assertFalse((self.home / "probe").exists(), results[1])
        self.assertIn("allowed", results[2])
        self.assertEqual((self.repo / "written").read_text(), "x\n", results[3])
        self.assertEqual([path for path in absent if path.is_dir()], [])


if __name__ == "__main__":
    unittest.main()
