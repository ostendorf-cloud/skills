# SPDX-License-Identifier: Apache-2.0
"""Tests of the secret guard: every rule with a blocked call and a similar one that passes."""

import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins/guardrails/hooks"))

import secret_guard  # noqa: E402
from guardrails_case import (  # noqa: E402
    GITHUB_TOKEN,
    PRIVATE_KEY,
    RepositoryCase,
    payload,
    run_hook,
)


class SecretCase(RepositoryCase):
    def reasons(self, command: str = "", tool: str = "Bash", path: str = "") -> str:
        verdict = secret_guard.judge(self.call(command, tool, path))
        return "\n".join(verdict.reasons)

    def assert_denied(self, *commands: str) -> None:
        for command in commands:
            self.assertTrue(self.reasons(command), command)

    def assert_passes(self, *commands: str) -> None:
        for command in commands:
            self.assertEqual(self.reasons(command), "", command)


class Printing(SecretCase):
    def test_secret_stores(self):
        self.assert_denied(
            "bao read secret/a",
            "vault kv get -field=x secret/a",
            "bao print token",
            "tofu output -json",
            "terraform -chdir=infra state pull",
            "tofu show",
            "tofu console",
            "gh auth token",
            "gh auth status --show-token",
            "bws secret list",
            "bw get password x",
            "op read op://a/b",
            "op item get x",
            "pass show a",
            "sops -d a.yaml",
            "sops decrypt a.yaml",
            "aws secretsmanager get-secret-value --secret-id a",
            "gcloud secrets versions access latest",
            "az keyvault secret show -n a",
            "security find-generic-password -s a -w",
            "ls && sh -c 'gh auth token'",
        )

    def test_similar_commands_pass(self):
        self.assert_passes(
            "bao kv list secret/",
            "vault status",
            "tofu plan",
            "terraform state list",
            "gh auth status",
            "gh pr view",
            "bws project list",
            "op item list",
            "pass ls",
            "sops -e a.yaml",
            "aws secretsmanager list-secrets",
            "gcloud secrets list",
            "security find-generic-password -s a",
        )

    def test_kubectl(self):
        self.assert_denied(
            "kubectl -n x get secret a -o yaml",
            "kubectl get -n x secrets -ojson",
            "kubectl get secret/a --output=jsonpath={.data}",
            "kubectl get cm,secret -o yaml",
            "kubectl get secret a --template={{.data}}",
        )
        self.assert_passes(
            "kubectl get secret",
            "kubectl get secret -o name",
            "kubectl -n x get secrets -o wide",
            "kubectl get pod secret-reader -o yaml",
            "kubectl describe secret a",
        )

    def test_variables(self):
        self.assert_denied(
            "env",
            "env | grep A",
            "printenv",
            "printenv GH_TOKEN",
            "echo $GH_TOKEN",
            'echo "${API_KEY}"',
            "printf '%s' $DB_PASSWORD",
            "echo ${CLIENT_SECRET:-none}",
        )
        self.assert_passes(
            "env FOO=1 make",
            "printenv HOME",
            "echo $MONKEY",
            'echo "${GH_TOKEN:+set}"',
            "echo ${#GH_TOKEN}",
            "command -v env",
        )


class Files(SecretCase):
    def test_secret_files(self):
        for name in (
            ".env",
            ".env.production",
            ".netrc",
            "id_rsa",
            "id_ed25519",
            "kubeconfig",
            "talosconfig",
            "a.tfstate.backup",
            "secrets.prod.tfvars",
            "server.key",
            "tls-private-key.pem",
        ):
            with self.subTest(name=name):
                for tool in ("Read", "Edit", "Write", "NotebookEdit"):
                    self.assertTrue(self.reasons(tool=tool, path=str(self.repo / name)))
                self.assert_denied(f"cat {name}", f"head -n 3 ./{name}", f"base64 < {name}")

    def test_similar_files_pass(self):
        for name in (".env.example", ".env.sample", ".env.template", ".env.dist", "id_rsa.pub",
                     "main.tf", "environment.ts"):  # fmt: skip
            with self.subTest(name=name):
                self.assertEqual(self.reasons(tool="Read", path=str(self.repo / name)), "")
        self.assert_passes("cat README.md", "ls .env", "grep KEY .env.example")

    def test_pem_counts_by_its_content(self):
        self.file("key.pem", PRIVATE_KEY)
        self.file("ca.pem", "-----BEGIN CERTIFICATE-----\n")
        self.assert_denied("cat key.pem")
        self.assert_passes("cat ca.pem")

    def test_a_here_string_is_not_a_file(self):
        self.assert_denied("cat < .env")
        self.assert_passes("cat <<< .env", f"base64 <<< {'a' * 5000}.pem")

    def test_symlinks_are_resolved(self):
        self.file(".env")
        (self.repo / "settings.txt").symlink_to(".env")
        self.assert_denied("cat settings.txt")

    def test_folders_of_ssh_and_gpg(self):
        self.assert_denied("cat ~/.ssh/config", "cat ~/.gnupg/private-keys-v1.d/a")
        self.assert_passes("cat ~/.sshfs")


class Commit(SecretCase):
    def setUp(self) -> None:
        super().setUp()
        # Without gitleaks on the path, so that the patterns are what is tested.
        folder = self.home / "bin"
        folder.mkdir()
        for name in os.environ["PATH"].split(os.pathsep):
            if (found := os.path.join(name, "git")) and os.access(found, os.X_OK):
                (folder / "git").symlink_to(found)
                break
        self.path = str(folder)
        os.environ["PATH"] = self.path

    def stage(self, name: str, content: str) -> None:
        self.file(name, content)
        self.git("add", "--force", name)

    def test_staged_token(self):
        self.stage("a.txt", f"one\ntoken = {GITHUB_TOKEN}\n")
        reasons = self.reasons("git commit -m 'fix: a'")
        self.assertIn("a.txt:2 holds a GitHub token", reasons)
        self.assertNotIn(GITHUB_TOKEN, reasons)

    def test_staged_private_key(self):
        self.stage("notes", PRIVATE_KEY)
        self.assertIn("private key", self.reasons("git commit"))

    def test_staged_secret_file(self):
        self.stage("sub/.env", "A=1\n")
        self.assertIn("sub/.env is a secret file", self.reasons("git -C sub commit"))

    def test_clean_commit_passes(self):
        self.stage("a.txt", "token = $TOKEN\n")
        self.stage(".env.example", "A=\n")
        self.assert_passes("git commit -m 'fix: a'")

    def test_staging_in_the_same_call(self):
        for command, way in (
            ("git add a b && git commit -m x", "`git add a b`"),
            ("git commit -am x", "`git add -u`"),
            ("git commit -m x a.txt", "`git add -- a.txt`"),
            ("git commit -p", "`git add <paths>`"),
        ):
            with self.subTest(command=command):
                self.assertIn(way, self.reasons(command))
        self.assert_passes("git commit -m x", "git commit -m x && git add a")

    def gitleaks(self, script: str) -> None:
        path = self.home / "bin" / "gitleaks"
        path.write_text(f"#!/bin/sh\n{script}\n", encoding="utf-8")
        path.chmod(0o755)

    def test_gitleaks_names_file_and_line(self):
        report = json.dumps([{"File": "a.txt", "StartLine": 7, "RuleID": "rule"}])
        # The report path is the second to last argument.
        self.gitleaks(
            'while [ "$1" != "--report-path" ]; do shift; done\n'
            f"printf '%s' '{report}' > \"$2\"\nexit 3"
        )
        self.assertIn("a.txt:7 holds a secret (rule)", self.reasons("git commit"))
        self.gitleaks("exit 0")
        self.assert_passes("git commit")

    def test_gitleaks_that_cannot_run(self):
        self.gitleaks("exit 1")
        self.stage("a.txt", GITHUB_TOKEN)
        verdict = secret_guard.judge(self.call("git commit"))
        self.assertIn("a.txt:1", "".join(verdict.reasons))
        self.assertIn("patterns only", "".join(verdict.notes))


class Directories(SecretCase):
    UNKNOWN = (
        'cd "$(git rev-parse --show-toplevel)" && git commit -m x',
        "cd $(git rev-parse --show-toplevel) && git commit -m x",
        "cd $REPO && git commit -m x",
        'git -C "$REPO" commit -m x',
        "cd missing; git commit -m x",
        "cd - && git commit -m x",
        "popd && git commit -m x",
        "git --git-dir=other/.git commit -m x",
        "git --work-tree other commit -m x",
        "GIT_DIR=other/.git git commit -m x",
        "env -C other git commit -m x",
    )

    def test_a_commit_in_an_unknown_directory(self):
        for command in self.UNKNOWN:
            with self.subTest(command=command):
                self.assertIn("cannot be found", self.reasons(command))

    def test_a_commit_in_a_known_directory(self):
        (self.repo / "sub").mkdir()
        self.assert_passes(
            "cd sub && git commit -m x",
            "cd && cd repo && git commit -m x",
            f"cd $X; cd {self.repo} && git commit -m x",
            "pushd sub && git commit -m x",
            "git -C sub commit -m x",
        )

    def test_a_folder_that_is_no_repository(self):
        self.assertIn("cannot be found", self.reasons("cd && git commit -m x"))

    def test_a_read_follows_cd(self):
        self.file("certs/server.pem", PRIVATE_KEY)
        self.file("certs/ca.pem", "-----BEGIN CERTIFICATE-----\n")
        self.assert_denied("cd certs && cat server.pem", "cd certs; head < server.pem")
        self.assert_passes("cd certs && cat ca.pem")

    def test_a_read_in_an_unknown_directory(self):
        self.assert_denied("cd $X && cat server.pem")
        self.assert_passes("cd $X && cat README.md", f"cd $X && cat {self.repo}/README.md")

    def test_the_staging_denial_names_the_directory(self):
        certs = self.repo / "certs"
        certs.mkdir()
        for command, way in (
            ("cd certs && git add . && git commit -m x", f"`cd {certs} && git add .`"),
            ("cd certs && git commit -am x", f"`cd {certs} && git add -u`"),
            ("git -C certs commit -am x", f"`cd {certs} && git add -u`"),
            ("git -C certs add . && git -C certs commit -m x", "`git -C certs add .`"),
            ("cd $X && git add . && git commit -m x", "`cd <path> && git add .`"),
        ):
            with self.subTest(command=command):
                self.assertIn(way, self.reasons(command))
        self.assertIn("`git add .`", self.reasons("git add . && git commit -m x"))


class Subcommands(SecretCase):
    def test_words_after_the_subcommand_print_nothing(self):
        self.assert_passes(
            "bao policy read admin",
            "vault secrets list",
            "tofu workspace show",
            "terraform providers schema",
            "tofu -chdir=infra workspace show",
            "op vault get read",
        )

    def test_global_options_before_the_subcommand(self):
        self.assert_denied(
            "vault -namespace x read secret/a",
            "bao -address=https://bao.example.com kv get secret/a",
            "tofu -chdir=infra output",
            "aws --profile p --region r secretsmanager get-secret-value",
            "gcloud --project p secrets versions access latest",
            "az --subscription s keyvault secret show",
            "op --account a read op://a/b",
            "bws -t x secret list",
        )


class UnknownOptions(SecretCase):
    def test_the_value_of_any_option_hides_nothing(self):
        self.assert_denied(
            "bw --session abc get password x",
            "gcloud --verbosity error secrets versions access latest",
            "gcloud --impersonate-service-account a secrets versions access latest",
            "gcloud secrets --verbosity error versions access latest",
            "aws --ca-bundle f secretsmanager get-secret-value",
            "aws --cli-read-timeout 5 secretsmanager get-secret-value",
            "sops --input-type yaml decrypt f",
            "gh --some-option x auth status --show-token",
            "bao -non-interactive read secret/a",
        )

    def test_similar_commands_pass(self):
        self.assert_passes(
            "bw --session abc list folders",
            "gcloud --verbosity error secrets list",
            "aws --ca-bundle f secretsmanager list-secrets",
            "sops --input-type yaml encrypt f",
            "bao -namespace x policy list",
            "tofu -chdir=infra workspace show",
        )


class Program(RepositoryCase):
    def test_deny_a_file_tool(self):
        result = run_hook(
            "secret_guard.py",
            payload("NotebookEdit", str(self.repo), notebook_path=str(self.repo / ".env")),
        )
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")

    def test_pass(self):
        result = run_hook("secret_guard.py", payload("Read", str(self.repo), file_path="a"))
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_broken_input(self):
        result = run_hook("secret_guard.py", "null")
        self.assertEqual(result.returncode, 1)
        self.assertIn("guardrails: secret guard failed:", result.stderr)


if __name__ == "__main__":
    unittest.main()
