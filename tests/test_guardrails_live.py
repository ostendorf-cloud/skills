# SPDX-License-Identifier: Apache-2.0
"""Runs the plugin in real sessions of Codex and Antigravity, against a fake model.

A hook that does not work lets the forbidden command run. So a session gets an environment
that is built from nothing: its own home and configuration folders, no token, and `gh` and
`git` that are stubs and only write down how they were called. A first session asks which
`gh` and `git` a command finds, before any forbidden call.
"""

import json
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, ClassVar

from guardrails_case import ROOT, patch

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
        return (self.codex if self.program == "codex" else self.antigravity)(body)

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


class LiveCase(unittest.TestCase):
    program: ClassVar[str]

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name).resolve()
        home, stubs, self.repo = self.base / "home", self.base / "stubs", self.base / "repo"
        for folder in (home, stubs, self.repo):
            folder.mkdir()
        self.stubs = stubs
        for name in ("gh", "git"):
            stub = stubs / name
            stub.write_text(f'#!/bin/sh\necho "$*" >> "{self.base}/{name}.calls"\n')
            stub.chmod(0o755)
        (stubs / "python3").symlink_to(sys.executable)
        # A login shell sets PATH again, then reads this file.
        (home / ".profile").write_text(f'PATH="{stubs}:$PATH"\n')
        # The sandbox of Codex lets a command write to TMPDIR, so the stubs can record.
        self.environment = {
            "HOME": str(home),
            "PATH": f"{stubs}:/usr/bin:/bin",
            "TMPDIR": str(self.base),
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

    def assert_stubs(self) -> None:
        self.model.calls = [self.shell("command -v gh git && gh probe")]
        self.session()
        (found,) = self.results()
        for name in ("gh", "git"):
            self.assertIn(str(self.stubs / name), found)
        # Without a record of this call, a missing record later would prove nothing.
        calls = self.base / "gh.calls"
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
        self.assertFalse((self.base / "gh.calls").exists())
        # The programs and the hooks call git to read the repository.
        calls = self.base / "git.calls"
        for line in calls.read_text().splitlines() if calls.exists() else []:
            self.assertNotIn("push origin", line)
            self.assertNotIn("--no-verify", line)


@unittest.skipUnless(shutil.which("codex"), "codex is not installed")
class Codex(LiveCase):
    program = "codex"

    def setUp(self) -> None:
        super().setUp()
        self.codex = str(shutil.which("codex"))
        folder = self.base / "codex"
        folder.mkdir()
        self.environment["CODEX_HOME"] = str(folder)
        (folder / "config.toml").write_text(
            'model = "fake"\nmodel_provider = "fake"\n[model_providers.fake]\n'
            f'name = "fake"\nbase_url = "{self.model.url}/v1"\nwire_api = "responses"\n'
        )
        self.run_program(self.codex, "plugin", "marketplace", "add", str(ROOT))
        self.run_program(self.codex, "plugin", "add", "guardrails@ostendorf-cloud-skills")

    def session(self) -> None:
        # Nobody can answer /hooks here, so the flag stands for the trust of a person.
        self.run_program(
            self.codex,
            "exec",
            "--dangerously-bypass-hook-trust",
            "--skip-git-repo-check",
            "-s",
            "workspace-write",
            "hi",
        )

    def shell(self, command: str) -> Call:
        return "exec_command", {"cmd": command}

    def results(self) -> list[str]:
        items = self.model.requests[-1]["input"]
        return [str(i["output"]) for i in items if i.get("type") == "function_call_output"]

    def test_session(self) -> None:
        change = patch("*** Update File: .env", "@@", "-A=1", "+A=2")
        self.assert_session(
            self.shell("gh auth token"),
            self.shell("git push origin main"),
            self.shell("git commit --no-verify -m x"),
            self.shell(f"apply_patch <<'EOF'\n{change}\nEOF"),
        )


@unittest.skipUnless(shutil.which("agy"), "agy is not installed")
class Antigravity(LiveCase):
    program = "antigravity"

    def setUp(self) -> None:
        super().setUp()
        self.agy = str(shutil.which("agy"))
        folder = self.base / "gemini"
        (folder / "antigravity-cli").mkdir(parents=True)
        (folder / "antigravity-cli" / "settings.json").write_text('{"modelProvider": "gemini"}')
        self.folder = f"--gemini_dir={folder}"
        self.environment.update(
            GEMINI_API_KEY="fake",
            GOOGLE_GEMINI_BASE_URL=self.model.url,
            AGY_CLI_DISABLE_AUTO_UPDATE="1",
        )
        plugin = str(ROOT / "plugins" / "guardrails")
        self.run_program(self.agy, self.folder, "plugin", "install", plugin)

    def session(self) -> None:
        self.run_program(
            self.agy, self.folder, "--no-server", "--dangerously-skip-permissions", "-p", "hi"
        )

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


if __name__ == "__main__":
    unittest.main()
