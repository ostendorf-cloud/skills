# SPDX-License-Identifier: Apache-2.0
"""Starts `scripts/site_server.py` on a free local port and stops it again.

Another process can take the port between the choice and the bind of the server. The server then
ends with `address already in use`, and it is started again on a new port.
"""

from __future__ import annotations

import contextlib
import http.client
import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Callable, Iterator, Mapping
from pathlib import Path
from typing import IO

SERVER = Path(__file__).resolve().parent / "site_server.py"
ATTEMPTS = 3
START_TIMEOUT = 15.0
PORT_TAKEN = "address already in use"


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def wait_healthy(process: subprocess.Popen[bytes], port: int) -> bool:
    """Whether the server of this process answers. False when the process ended or the time is
    over. Another server can hold the port, so an answer counts only while the process runs."""
    deadline = time.monotonic() + START_TIMEOUT
    while process.poll() is None and time.monotonic() < deadline:
        try:
            url = f"http://127.0.0.1:{port}/healthz"
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return process.poll() is None
        except OSError, http.client.HTTPException:
            pass
        time.sleep(0.1)
    return False


def stop(process: subprocess.Popen[bytes]) -> None:
    process.send_signal(signal.SIGTERM)
    process.wait(timeout=20)


def read(errors: IO[bytes]) -> str:
    errors.seek(0)
    return errors.read().decode("utf-8", "replace")


@contextlib.contextmanager
def serve(
    name: str,
    settings: Callable[[int], Mapping[str, str]],
    pick_port: Callable[[], int] = free_port,
) -> Iterator[int]:
    """Runs the server of a site and yields its port. `settings` gives the STATIC_SERVER_*
    variables for a port, because the public address can hold the port."""
    for _ in range(ATTEMPTS):
        port = pick_port()
        with tempfile.TemporaryFile() as errors:
            process = subprocess.Popen(
                [sys.executable, str(SERVER)],
                env={**os.environ, **settings(port)},
                stdout=subprocess.DEVNULL,
                stderr=errors,
            )
            healthy = False
            try:
                healthy = wait_healthy(process, port)
                ended = process.poll() is not None
                if healthy:
                    yield port
            finally:
                stop(process)
                # What the server wrote while it served, so that no traceback is lost.
                if healthy:
                    sys.stderr.write(read(errors))
            if healthy:
                return
            message = read(errors)
            if not ended:
                raise RuntimeError(
                    f"{name} did not start in {START_TIMEOUT:.0f} seconds: {message}"
                )
            if PORT_TAKEN not in message.lower():
                raise RuntimeError(f"{name} did not start: {message}")
    raise RuntimeError(f"{name} did not start: the port was taken {ATTEMPTS} times")
