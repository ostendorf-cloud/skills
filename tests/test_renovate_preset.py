# SPDX-License-Identifier: Apache-2.0
"""Tests of the package name that the Renovate preset writes into a commit subject.

The test takes the patterns and replacements out of commitMessageTopic and applies them
with the module re. It covers the regular expressions, not the template engine of Renovate.
"""

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import commit_msg  # noqa: E402 - after the path above

HELPER = re.compile(r"replace '([^']*)' '([^']*)'")

# depName, expected topic, type of the commit, version or short digest
SHORTENED = (
    (
        "github.com/prometheus-operator/prometheus-operator/pkg/apis/monitoring",
        "prometheus-operator/monitoring",
        "fix",
        "v0.96.0",
    ),
    ("docker.io/nginxinc/nginx-unprivileged", "nginxinc/nginx-unprivileged", "chore", "56b8272"),
    ("docker.io/nginxinc/nginx-unprivileged", "nginxinc/nginx-unprivileged", "chore", "v1.31.7"),
    ("docker.io/library/golang", "library/golang", "chore", "73ccbb5"),
    ("docker.io/library/alpine", "library/alpine", "chore", "deacde4"),
    ("docker.io/oliver006/redis_exporter", "oliver006/redis_exporter", "chore", "v1.100.0"),
    ("github:helm-unittest/helm-unittest", "helm-unittest/helm-unittest", "chore", "v1.3.0"),
    ("go:golang.org/x/vuln/cmd/govulncheck", "x/govulncheck", "chore", "v1.11.0"),
    ("github.com/modelcontextprotocol/go-sdk", "modelcontextprotocol/go-sdk", "fix", "v1.9.1"),
    ("github.com/yuin/goldmark/v2", "yuin/goldmark", "fix", "v2.0.0"),
)

UNCHANGED = ("@types/node", "@testing-library/user-event", "node", "k8s.io/utils")


def topic(dep_name: str) -> str:
    preset = json.loads((ROOT / "renovate" / "default.json").read_text(encoding="utf-8"))
    templates = [
        rule["commitMessageTopic"]
        for rule in preset["packageRules"]
        if "commitMessageTopic" in rule
    ]
    (template,) = templates
    # The helpers are nested, so the last one in the text runs first.
    for pattern, replacement in reversed(HELPER.findall(template)):
        dep_name = re.sub(pattern, replacement.replace("$", "\\"), dep_name)
    return dep_name


def subject(kind: str, name: str, version: str) -> str:
    return f"{kind}(deps): update {name} to {version}"


class CommitMessageTopic(unittest.TestCase):
    def test_long_names_are_shortened_to_owner_and_name(self) -> None:
        for dep_name, expected, kind, version in SHORTENED:
            with self.subTest(dep_name=dep_name, version=version):
                self.assertEqual(topic(dep_name), expected)
                text = subject(kind, topic(dep_name), version)
                self.assertEqual(commit_msg.check_subject(text), [])

    def test_short_names_stay(self) -> None:
        for dep_name in UNCHANGED:
            with self.subTest(dep_name=dep_name):
                self.assertEqual(topic(dep_name), dep_name)

    def test_a_name_that_stays_too_long_is_not_cut(self) -> None:
        name = "an-organization-with-a-long-name/a-repository-with-a-long-name"
        self.assertEqual(topic(f"github.com/{name}"), name)
        text = subject("chore", topic(f"github.com/{name}"), "v1.100.0")
        self.assertEqual(
            commit_msg.check_subject(text),
            [f"the subject has {len(text)} characters, at most 72 are allowed"],
        )


if __name__ == "__main__":
    unittest.main()
