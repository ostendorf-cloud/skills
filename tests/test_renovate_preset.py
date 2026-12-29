# SPDX-License-Identifier: Apache-2.0
"""Tests of Renovate rules, cluster pins and commit subjects.

The test takes the patterns and replacements out of commitMessageTopic and applies them
with the module re. It covers the regular expressions, not the template engine of Renovate.
"""

import ast
import json
import re
import sys
import unittest
from dataclasses import dataclass
from itertools import product
from pathlib import Path, PurePosixPath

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


@dataclass(frozen=True)
class Entry:
    fields: dict[str, object]

    def strings(self, key: str) -> list[str]:
        values = self.fields[key]
        if not isinstance(values, list) or not all(isinstance(v, str) for v in values):
            raise ValueError(key)
        return values

    def string(self, key: str) -> str:
        value = self.fields[key]
        if not isinstance(value, str):
            raise ValueError(key)
        return value

    def matches(self, filters: dict[str, str]) -> bool:
        return all(
            any(
                PurePosixPath(value).full_match(pattern)
                if key == "matchFileNames"
                else pattern in ("*", value)
                for pattern in self.strings(key)
            )
            for key, value in filters.items()
            if key in self.fields
        )


def entries(config: Entry, key: str) -> list[Entry]:
    values = config.fields[key]
    if not isinstance(values, list) or not all(isinstance(v, dict) for v in values):
        raise ValueError(key)
    return [Entry(v) for v in values]


def config(path: str) -> Entry:
    data = json.loads((ROOT / path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(path)
    return Entry(data)


IMAGES = ("rancher/k3s", "docker.io/rancher/k3s")
SCRIPTS = ("scripts/chart_install.py", "scripts/check_chart_install.py")
ROUTINE = ("minor", "patch", "digest", "pin", "pinDigest")
CLUSTER = "k3s and kubectl"
MANUAL = "generators and chart values"


class PackageRules(unittest.TestCase):
    def setUp(self) -> None:
        preset = config("renovate/default.json")
        self.assertEqual(preset.string("minimumReleaseAge"), "5 days")
        self.rules = entries(preset, "packageRules")

    def effective(
        self, manager: str, source: str, name: str, package: str, path: str, update: str
    ) -> Entry:
        filters = {
            "matchManagers": manager,
            "matchDatasources": source,
            "matchDepNames": name,
            "matchPackageNames": package,
            "matchFileNames": path,
            "matchUpdateTypes": update,
        }
        result: dict[str, object] = {}
        for rule in self.rules:
            if rule.matches(filters):
                result.update(rule.fields)
        return Entry(result)

    def test_typescript_only(self) -> None:
        (hold,) = [rule for rule in self.rules if "allowedVersions" in rule.fields]
        self.assertNotIn("matchUpdateTypes", hold.fields)
        self.assertEqual(hold.strings("matchDatasources"), ["npm"])
        self.assertEqual(hold.strings("matchPackageNames"), ["typescript"])
        rule = self.effective("npm", "npm", "typescript", "typescript", "package.json", "major")
        limit = rule.string("allowedVersions")
        self.assertEqual(limit, "<7")
        self.assertEqual([major for major in (6, 7) if major < int(limit[1:])], [6])
        for name in ("vue-tsc", "openapi-typescript", "@types/node"):
            rule = self.effective("npm", "npm", name, name, "package.json", "major")
            self.assertNotIn("allowedVersions", rule.fields)

    def test_update_policy(self) -> None:
        targets = [
            ("mise", "github-releases", "kubectl", "kubernetes/kubernetes", "mise.toml", CLUSTER),
            ("mise", "github-releases", "sqlc", "sqlc-dev/sqlc", "mise.toml", MANUAL),
            ("mise", "github-releases", "helm-docs", "norwoodj/helm-docs", "mise.toml", MANUAL),
            (
                "mise",
                "go",
                "oapi-codegen",
                "github.com/oapi-codegen/oapi-codegen/v2/cmd/oapi-codegen",
                "mise.toml",
                MANUAL,
            ),
            ("npm", "npm", "openapi-typescript", "openapi-typescript", "package.json", MANUAL),
            ("npm", "npm", "vue", "vue", "package.json", None),
            ("mise", "github-releases", "helm", "helm/helm", "mise.toml", None),
            ("custom.regex", "docker", "base", "base", "build/docs/Containerfile", None),
        ]
        targets.extend(
            ("custom.regex", "docker", image, image, SCRIPTS[0], CLUSTER) for image in IMAGES
        )
        for manager in ("helm-values", "custom.regex"):
            targets.append((manager, "docker", "curl", "curl", "charts/app/values.yaml", MANUAL))
            targets.append((manager, "docker", "curl", "curl", "charts/app/ci/values.yaml", None))
        for manager, source, name, package, path, group in targets:
            for update in (*ROUTINE, "major"):
                with self.subTest(manager=manager, name=name, path=path, update=update):
                    policy = self.effective(manager, source, name, package, path, update)
                    expected = group
                    if group is None and update in ("patch", "minor"):
                        expected = "minor and patch updates"
                    if update == "major" and group != MANUAL:
                        expected = None
                    self.assertEqual(policy.fields.get("groupName"), expected)
                    self.assertIs(
                        policy.fields.get("automerge"), update != "major" and group != MANUAL
                    )

    def test_local_config(self) -> None:
        local = config("renovate.json")
        self.assertEqual(
            local.strings("extends"), ["github>ostendorf-cloud/skills//renovate/default"]
        )
        base, chart = entries(local, "customManagers")
        self.assertIn("ARG BASE=", base.strings("matchStrings")[0])
        self.assertEqual(chart.strings("managerFilePatterns"), [r"/^charts/skills/values\.yaml$/"])
        self.assertIn("repository:", chart.strings("matchStrings")[0])
        self.assertNotIn("K3S_IMAGE", str(local.fields))
        (exclusion,) = entries(local, "packageRules")
        self.assertEqual(exclusion.strings("matchManagers"), ["dockerfile"])
        self.assertEqual(
            exclusion.strings("matchPackageNames"), ["ghcr.io/ostendorf-cloud/static-server"]
        )
        self.assertIs(exclusion.fields["enabled"], False)


def regex(pattern: str) -> re.Pattern[str]:
    return re.compile(pattern.replace("(?<", "(?P<"))


def render(manager: Entry, match: re.Match[str], tag: str, digest: str) -> str:
    if "autoReplaceStringTemplate" not in manager.fields:
        return (
            match[0]
            .replace(match["currentValue"], tag or match["currentValue"])
            .replace(match["currentDigest"], digest)
        )
    template = manager.string("autoReplaceStringTemplate")
    template = re.sub(
        r"{{#if newValue}}(.*?){{else}}(.*?){{/if}}", lambda m: m[1] if tag else m[2], template
    )
    values = dict(match.groupdict(), newValue=tag, newDigest=digest)
    return re.sub(r"{{{(\w+)}}}", lambda m: values[m[1]], template)


class ClusterPins(unittest.TestCase):
    def setUp(self) -> None:
        self.managers = entries(config("renovate/default.json"), "customManagers")

    def matches(self, path: str, text: str) -> list[tuple[Entry, re.Match[str]]]:
        return [
            (m, match)
            for m in self.managers
            if any(re.search(p[1:-1], path) for p in m.strings("managerFilePatterns"))
            for pattern in m.strings("matchStrings")
            for match in regex(pattern).finditer(text)
        ]

    def test_unrelated_pins(self) -> None:
        for literal in (
            '"rancher/k3s:v1.2.3-k3s1@sha256:' + "a" * 64 + '"',
            '("rancher/k3s:v1.2.3-k3s1@" "sha256:' + "a" * 64 + '")',
        ):
            text = "K3S_IMAGE = " + literal
            for path in (
                "other/chart_install.py",
                "scripts/chart_installXpy",
                "scripts/chart_install.py.bak",
            ):
                self.assertFalse(self.matches(path, text))
            for other in ("MY_" + text, "# " + text, text.replace("rancher", "example")):
                self.assertFalse(self.matches(SCRIPTS[0], other))

    def test_updates(self) -> None:
        for path, image, split, tag in product(
            SCRIPTS, IMAGES, (None, "", "sha256:"), ("", "v1.38.0-k3s2")
        ):
            with self.subTest(path=path, image=image, split=split, tag=tag):
                self.check_update(path, image, split, tag)

    def check_update(self, path: str, image: str, split: str | None, tag: str) -> None:
        old = "v1.37.4-k3s12"
        digest = "sha256:" + "a" * 64
        new = "sha256:" + "b" * 64
        literal = f'"{image}:{old}@{digest}"'
        if split is not None:
            literal = f'(\n    "{image}:{old}@{split}"\n    "{digest.removeprefix(split)}"\n)'
        text = f"# test\nK3S_IMAGE = {literal}  # keep\n"
        ((manager, match),) = self.matches(path, text)
        self.assertEqual(manager.string("datasourceTemplate"), "docker")
        self.assertEqual(match["depName"], image)
        self.assertEqual(match["currentValue"], old)
        self.assertEqual(match["currentDigest"], digest.removeprefix(split or ""))
        version = regex(manager.string("versioningTemplate").removeprefix("regex:"))
        parsed = version.fullmatch(old)
        if parsed is None:
            self.fail(old)
        self.assertEqual(
            parsed.groupdict(), {"major": "1", "minor": "37", "patch": "4", "build": "12"}
        )
        updated = text[: match.start()] + render(manager, match, tag, new) + text[match.end() :]
        self.assertTrue(updated.startswith("# test\nK3S_IMAGE = "))
        self.assertTrue(updated.endswith("  # keep\n"))
        self.assertEqual(updated.count("\n"), 2 if split is None else 5)
        assignment = ast.parse(updated).body[0]
        if not isinstance(assignment, ast.Assign):
            self.fail(updated)
        self.assertEqual(ast.literal_eval(assignment.value), f"{image}:{tag or old}@{new}")
        ((again, pin),) = self.matches(path, updated)
        self.assertIs(again, manager)
        self.assertEqual(pin["currentDigest"], new)
        self.assertEqual(render(again, pin, "", new), pin[0])


def topic(dep_name: str) -> str:
    (template,) = [
        rule.string("commitMessageTopic")
        for rule in entries(config("renovate/default.json"), "packageRules")
        if "commitMessageTopic" in rule.fields
    ]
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
