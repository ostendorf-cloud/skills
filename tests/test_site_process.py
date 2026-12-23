# SPDX-License-Identifier: Apache-2.0
"""Tests of the start of the site server, with a small site and the real server."""

import contextlib
import io
import socket
import sys
import tempfile
import threading
import unittest
import urllib.request
from collections.abc import Callable, Iterator
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import site_process  # noqa: E402 - after the path above


@contextlib.contextmanager
def held_port(answer: bytes = b"") -> Iterator[int]:
    """A port that a socket of the test holds. With `answer` it sends that to every client."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        sock.listen()

        def respond() -> None:
            with contextlib.suppress(OSError):
                while True:
                    client, _ = sock.accept()
                    with client:
                        client.recv(1024)
                        client.sendall(answer)

        thread = threading.Thread(target=respond, daemon=True)
        if answer:
            thread.start()
        try:
            yield int(sock.getsockname()[1])
        finally:
            if answer:
                sock.shutdown(socket.SHUT_RDWR)
                thread.join(timeout=5)


class Serve(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.site = Path(folder.name)
        (self.site / "index.html").write_text("<h1>own site</h1>")
        self.picked: list[int] = []

    def settings(self, directory: Path | None = None) -> Callable[[int], dict[str, str]]:
        return lambda port: {
            "STATIC_SERVER_DIR": str(directory or self.site),
            "STATIC_SERVER_LISTEN_ADDR": f"127.0.0.1:{port}",
            "STATIC_SERVER_PUBLIC_URL": f"http://127.0.0.1:{port}",
            "STATIC_SERVER_MANIFEST": "",
        }

    def pick(self, *ports: int) -> Callable[[], int]:
        """Gives the ports in order, and then free ones."""
        remaining = list(ports)

        def pick_port() -> int:
            port = remaining.pop(0) if remaining else site_process.free_port()
            self.picked.append(port)
            return port

        return pick_port

    def page(self, port: int) -> str:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=5) as response:
            body: bytes = response.read()
        return body.decode()

    def assert_starts_on_the_second_port(self, taken: int) -> None:
        free = site_process.free_port()
        pick = self.pick(taken, free)
        with site_process.serve("s", self.settings(), pick) as port:
            self.assertEqual(port, free)
            self.assertIn("own site", self.page(port))
        self.assertEqual(self.picked, [taken, free])

    def test_a_taken_port_leads_to_a_new_one(self) -> None:
        with held_port() as taken:
            self.assert_starts_on_the_second_port(taken)

    def test_a_foreign_server_that_speaks_no_http_is_not_an_error(self) -> None:
        with held_port(b"SSH-2.0-Go\r\n") as taken:
            self.assert_starts_on_the_second_port(taken)

    def test_it_gives_up_when_every_port_is_taken(self) -> None:
        with held_port() as taken:
            pick = self.pick(taken, taken, taken, taken)
            with (
                self.assertRaisesRegex(RuntimeError, "taken 3 times"),
                site_process.serve("s", self.settings(), pick),
            ):
                self.fail("no server can run")
        self.assertEqual(len(self.picked), 3)

    def test_another_start_error_stops_at_once_with_the_message_of_the_server(self) -> None:
        missing = self.settings(self.site / "missing")
        with (
            self.assertRaisesRegex(RuntimeError, "is no folder"),
            site_process.serve("s", missing, self.pick()),
        ):
            self.fail("no server can run")
        self.assertEqual(len(self.picked), 1)

    def test_a_server_that_never_answers_is_not_started_again(self) -> None:
        with (
            mock.patch.object(site_process, "START_TIMEOUT", 0),
            self.assertRaisesRegex(RuntimeError, "did not start in"),
            site_process.serve("s", self.settings(), self.pick()),
        ):
            self.fail("no time to start")
        self.assertEqual(len(self.picked), 1)

    def test_the_server_is_gone_after_the_context(self) -> None:
        with site_process.serve("s", self.settings()) as port:
            self.page(port)
        with self.assertRaises(OSError):
            self.page(port)

    def test_the_server_is_gone_when_the_body_raises(self) -> None:
        ports: list[int] = []
        with (
            contextlib.redirect_stderr(io.StringIO()),
            self.assertRaises(KeyError),
            site_process.serve("s", self.settings()) as port,
        ):
            ports.append(port)
            raise KeyError("body")
        with self.assertRaises(OSError):
            self.page(ports[0])


if __name__ == "__main__":
    unittest.main()
