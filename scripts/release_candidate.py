# SPDX-License-Identifier: Apache-2.0
"""Installs the chart with the candidate images into the test namespace of the real cluster.

The workflow `release-candidate` calls this through the task `release:candidate`, after it pushed
the images of the head of main with the candidate tag. The script installs the chart from the
working tree with that tag, requests the pages of both sites through a port forward, runs
`helm test` and removes the release again. It does that also after a failure. Then it checks that
no resource of the release is left in the namespace.

The namespace exists beforehand, and the script neither creates nor deletes it. The access to the
cluster is the kubeconfig that KUBECONFIG names.

The packages are private until the first release is public. With REGISTRY_TOKEN the script creates
a pull secret in the namespace and deletes it at the end. The token goes to kubectl through stdin.

Needs RELEASE_TAG (the candidate tag), REPO_OWNER and CANDIDATE_NAMESPACE.

Usage:
    python scripts/release_candidate.py
"""

from __future__ import annotations

import base64
import contextlib
import http.client
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.request
from collections.abc import Callable, Iterator, Mapping, Sequence
from pathlib import Path

import chart_install
from release import CANDIDATE_PATTERN, IMAGES, registry_path

CHART = chart_install.CHART
RELEASE = "candidate"
REGISTRY_ACCESS_NAME = "candidate-registry"
REGISTRY_HOST = "ghcr.io"
INSTALL_TIMEOUT = "300s"
TEST_TIMEOUT = "180s"
# The components of the chart and the image of each.
COMPONENTS = {"landing": IMAGES["landing"][1], "docs": IMAGES["docs"][1]}
NAMESPACE_PATTERN = re.compile(r"[a-z0-9]([-a-z0-9]*[a-z0-9])?")

# Runs a command with an optional text for its stdin and returns its output.
Runner = Callable[[Sequence[str], str | None], str]


def settings(env: Mapping[str, str]) -> tuple[str, str, str]:
    """The candidate tag, the registry owner and the namespace. Empty or wrong values raise."""
    tag = env.get("RELEASE_TAG", "")
    owner = env.get("REPO_OWNER", "")
    namespace = env.get("CANDIDATE_NAMESPACE", "")
    if not CANDIDATE_PATTERN.fullmatch(tag):
        raise ValueError(f"RELEASE_TAG {tag!r} is not a candidate tag like candidate-0123456789ab")
    if not owner:
        raise ValueError("REPO_OWNER is empty")
    if not NAMESPACE_PATTERN.fullmatch(namespace):
        raise ValueError(f"CANDIDATE_NAMESPACE {namespace!r} is not a namespace name")
    if not env.get("KUBECONFIG"):
        raise ValueError("KUBECONFIG is empty")
    return tag, owner, namespace


def install_command(namespace: str, tag: str, owner: str, registry_access: bool) -> list[str]:
    """The install of the chart from the working tree. It never creates the namespace. A failed
    install is rolled back."""
    command = [
        "helm", "upgrade", "--install", RELEASE, str(CHART),
        "--namespace", namespace,
        "--values", str(CHART / "ci" / chart_install.LAYOUTS["hosts"][0]),
        "--wait", "--wait-for-jobs", "--rollback-on-failure",
        "--timeout", INSTALL_TIMEOUT,
    ]  # fmt: skip
    for component, image in COMPONENTS.items():
        command += [
            "--set", f"{component}.imageRepository={registry_path(owner, image)}",
            "--set", f"{component}.imageTag={tag}",
        ]  # fmt: skip
    if registry_access:
        command += ["--set", f"imagePullSecrets[0].name={REGISTRY_ACCESS_NAME}"]
    return command


def test_command(namespace: str) -> list[str]:
    return ["helm", "test", RELEASE, "--namespace", namespace, "--timeout", TEST_TIMEOUT, "--logs"]


def uninstall_command(namespace: str) -> list[str]:
    return ["helm", "uninstall", RELEASE, "--namespace", namespace, "--wait", "--ignore-not-found"]


def registry_access_manifest(owner: str, token: str) -> str:
    """The pull secret as a manifest for `kubectl apply -f -`, so the token is never an argument."""
    auth = base64.b64encode(f"{owner}:{token}".encode()).decode()
    config = {"auths": {REGISTRY_HOST: {"username": owner, "password": token, "auth": auth}}}
    return json.dumps(
        {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {"name": REGISTRY_ACCESS_NAME},
            "type": "kubernetes.io/dockerconfigjson",
            "data": {".dockerconfigjson": base64.b64encode(json.dumps(config).encode()).decode()},
        }
    )


def registry_access_commands(namespace: str) -> tuple[list[str], list[str]]:
    """Create (reads the manifest from stdin) and delete."""
    base = ["kubectl", "--namespace", namespace]
    return (
        [*base, "apply", "-f", "-"],
        [*base, "delete", "secret", REGISTRY_ACCESS_NAME, "--ignore-not-found"],
    )


def leftover_command(namespace: str) -> list[str]:
    """Lists every kind that the chart can create with the label of the release."""
    kinds = "all,ingress,httproute,configmap,secret,serviceaccount,networkpolicy,pdb"
    return [
        "kubectl", "--namespace", namespace, "get", kinds,
        "--selector", f"app.kubernetes.io/instance={RELEASE}",
        "--output", "name", "--ignore-not-found",
    ]  # fmt: skip


def forward_command(component: str, namespace: str) -> list[str]:
    """The port forward to the Service of a component. kubectl chooses the local port."""
    service = f"service/{chart_install.service_name(component, RELEASE)}"
    return [
        "kubectl", "--namespace", namespace, "port-forward", "--address", "127.0.0.1",
        service, ":3000",
    ]  # fmt: skip


def forwarded_port(output: str) -> int | None:
    """The local port in what kubectl prints when the forward is ready, or None."""
    found = re.search(r"^Forwarding from 127\.0\.0\.1:(\d+) -> ", output, re.M)
    return int(found.group(1)) if found else None


@contextlib.contextmanager
def port_forward(component: str, namespace: str) -> Iterator[int]:
    """A local port that forwards to the Service of a component. The chart of the candidate has no
    network policy, so the forward through the kubelet reaches the Service."""
    with tempfile.NamedTemporaryFile() as log:
        process = subprocess.Popen(
            forward_command(component, namespace), stdout=log, stderr=subprocess.STDOUT
        )
        # Read by name: a read through `log` would move the position that kubectl writes at.
        output = Path(log.name)
        try:
            deadline = time.monotonic() + 30
            while (port := forwarded_port(output.read_text(errors="replace"))) is None:
                if process.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError(
                        f"no port forward to {component}: {output.read_text(errors='replace')}"
                    )
                time.sleep(0.3)
            yield port
        finally:
            process.terminate()
            process.wait(timeout=10)
            # What kubectl wrote, for example why a request through the forward failed.
            print(output.read_text(errors="replace"), end="", file=sys.stderr)


def get(port: int, path: str) -> str:
    """The body of an answer. It tries for 30 seconds."""
    deadline = time.monotonic() + 30
    while True:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as response:
                body: bytes = response.read()
                return body.decode("utf-8", "replace")
        except (OSError, http.client.HTTPException) as error:
            if time.monotonic() > deadline:
                raise RuntimeError(f"no answer for {path}: {error!r}") from error
            time.sleep(0.5)


def check_pages(namespace: str) -> list[str]:
    """Requests the pages of the layout `hosts` through a port forward and lists what is wrong."""
    _, expectations = chart_install.LAYOUTS["hosts"]
    answers: dict[chart_install.Expectation, str] = {}
    for component in COMPONENTS:
        with port_forward(component, namespace) as port:
            for expectation in expectations:
                if expectation.component == component:
                    answers[expectation] = get(port, expectation.path)
    return chart_install.missing(expectations, answers)


def cleanup(run: Runner, namespace: str) -> list[str]:
    """Uninstalls the release, deletes the pull secret and lists what is left of the release in the
    namespace. Every step runs, and a failed step becomes a finding."""
    _, delete = registry_access_commands(namespace)
    problems: list[str] = []
    for command in (uninstall_command(namespace), delete):
        try:
            run(command, None)
        except (RuntimeError, OSError) as error:
            problems.append(str(error))
    try:
        left = run(leftover_command(namespace), None).split()
    except (RuntimeError, OSError) as error:
        problems.append(str(error))
    else:
        if left:
            problems.append(f"left in the namespace: {' '.join(left)}")
    return [f"cleanup: {problem}" for problem in problems]


def candidate(
    run: Runner,
    namespace: str,
    tag: str,
    owner: str,
    token: str = "",
    pages: Callable[[str], list[str]] = check_pages,
    diagnose: Callable[[str, str], None] = chart_install.diagnose,
) -> list[str]:
    """Installs, tests and removes the release. The removal runs after a failure too. Returns the
    findings. A failed command raises, after the cleanup, and the findings of the cleanup are
    printed to stderr then, because the exception is all the caller gets."""
    findings: list[str] = []
    create, _ = registry_access_commands(namespace)
    failed = True
    try:
        if token:
            run(create, registry_access_manifest(owner, token))
        run(install_command(namespace, tag, owner, bool(token)), None)
        run(test_command(namespace), None)
        findings += pages(namespace)
        failed = False
    except RuntimeError, OSError:
        diagnose(namespace, RELEASE)
        raise
    finally:
        problems = cleanup(run, namespace)
        if failed:
            for problem in problems:
                print(f"release candidate: {problem}", file=sys.stderr)
        else:
            findings += problems
    return findings


def command_runner(command: Sequence[str], stdin: str | None) -> str:
    """Runs a command in the repository, with a stdin that `chart_install.run` has no place for.
    A failure raises with the output of the command."""
    print("+", " ".join(command), flush=True)
    result = subprocess.run(
        list(command),
        cwd=chart_install.ROOT,
        check=False,
        input=stdin,
        text=True,
        capture_output=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"{command[0]} failed: {result.stdout}{result.stderr}")
    return result.stdout


def main(env: Mapping[str, str] | None = None, run: Runner = command_runner) -> int:
    env = os.environ if env is None else env
    try:
        tag, owner, namespace = settings(env)
        findings = candidate(run, namespace, tag, owner, env.get("REGISTRY_TOKEN", ""))
    except (ValueError, RuntimeError, OSError) as error:
        print(f"release candidate: {error}", file=sys.stderr)
        return 1
    for finding in findings:
        print(f"release candidate: {finding}", file=sys.stderr)
    print("release candidate:", "failed" if findings else "ok")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
