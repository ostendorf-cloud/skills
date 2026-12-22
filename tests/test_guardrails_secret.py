# SPDX-License-Identifier: Apache-2.0
"""Tests of the secret guard: every rule with a blocked call and a similar one that passes."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "plugins/guardrails/hooks"))

import secret_guard
from guardrails_case import (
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
    def test_secret_stores(self) -> None:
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

    def test_similar_commands_pass(self) -> None:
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

    def test_kubectl(self) -> None:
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

    def test_variables(self) -> None:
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
    def test_secret_files(self) -> None:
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

    def test_similar_files_pass(self) -> None:
        for name in (".env.example", ".env.sample", ".env.template", ".env.dist", "id_rsa.pub",
                     "main.tf", "environment.ts"):  # fmt: skip
            with self.subTest(name=name):
                self.assertEqual(self.reasons(tool="Read", path=str(self.repo / name)), "")
        self.assert_passes("cat README.md", "ls .env", "grep KEY .env.example")

    def test_pem_counts_by_its_content(self) -> None:
        self.file("key.pem", PRIVATE_KEY)
        self.file("ca.pem", "-----BEGIN CERTIFICATE-----\n")
        self.assert_denied("cat key.pem")
        self.assert_passes("cat ca.pem")

    def test_a_here_string_is_not_a_file(self) -> None:
        self.assert_denied("cat < .env")
        self.assert_passes("cat <<< .env", f"base64 <<< {'a' * 5000}.pem")

    def test_symlinks_are_resolved(self) -> None:
        self.file(".env")
        (self.repo / "settings.txt").symlink_to(".env")
        self.assert_denied("cat settings.txt")

    def test_folders_of_ssh_and_gpg(self) -> None:
        self.assert_denied("cat ~/.ssh/config", "cat ~/.gnupg/private-keys-v1.d/a")
        self.assert_passes("cat ~/.sshfs")


class Commit(SecretCase):
    def setUp(self) -> None:
        super().setUp()
        # Without gitleaks on the path, so that the patterns are what is tested.
        folder = self.home / "bin"
        folder.mkdir()
        for name in os.environ["PATH"].split(os.pathsep):
            if (found := Path(name) / "git") and os.access(found, os.X_OK):
                (folder / "git").symlink_to(found)
                break
        self.path = str(folder)
        os.environ["PATH"] = self.path

    def stage(self, name: str, content: str) -> None:
        self.file(name, content)
        self.git("add", "--force", name)

    def test_staged_token(self) -> None:
        self.stage("a.txt", f"one\ntoken = {GITHUB_TOKEN}\n")
        reasons = self.reasons("git commit -m 'fix: a'")
        self.assertIn("a.txt:2 holds a GitHub token", reasons)
        self.assertNotIn(GITHUB_TOKEN, reasons)

    def test_line_ends_stay_as_they_are(self) -> None:
        for end in ("\r", "\n", "\r\n"):
            with self.subTest(end=end):
                self.stage("a.txt", f"one{end}t={GITHUB_TOKEN}\n")
                self.assertIn("holds a GitHub token", self.reasons("git commit"))
        self.stage("a.txt", "one\rtwo\n")
        self.assert_passes("git commit")

    def test_staged_private_key(self) -> None:
        self.stage("notes", PRIVATE_KEY)
        self.assertIn("private key", self.reasons("git commit"))

    def test_staged_secret_file(self) -> None:
        self.stage("sub/.env", "A=1\n")
        self.assertIn("sub/.env is a secret file", self.reasons("git -C sub commit"))

    def test_clean_commit_passes(self) -> None:
        self.stage("a.txt", "token = $TOKEN\n")
        self.stage(".env.example", "A=\n")
        self.assert_passes("git commit -m 'fix: a'")

    def test_staging_in_the_same_call(self) -> None:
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

    def test_gitleaks_names_file_and_line(self) -> None:
        self.stage("a.txt", "one\ntwo\n")
        self.stage("b.txt", "three\n")
        # The third added line is the first line of b.txt.
        report = json.dumps([{"StartLine": 3, "RuleID": "rule"}])
        seen = self.home / "seen"
        self.gitleaks(
            f"echo \"$1\" > '{seen}'\n/bin/cat >> '{seen}'\n"
            'while [ "$1" != "--report-path" ]; do shift; done\n'
            f"printf '%s' '{report}' > \"$2\"\nexit 3"
        )
        self.assertIn("b.txt:1 holds a secret (rule)", self.reasons("git commit"))
        self.assertEqual(seen.read_text(encoding="utf-8"), "stdin\none\ntwo\nthree\n")
        self.gitleaks("exit 0")
        self.assert_passes("git commit")

    def test_gitleaks_that_cannot_run(self) -> None:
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

    def test_a_commit_in_an_unknown_directory(self) -> None:
        for command in self.UNKNOWN:
            with self.subTest(command=command):
                self.assertIn("cannot be found", self.reasons(command))

    def test_a_commit_in_a_known_directory(self) -> None:
        (self.repo / "sub").mkdir()
        self.assert_passes(
            "cd sub && git commit -m x",
            "cd && cd repo && git commit -m x",
            f"cd $X; cd {self.repo} && git commit -m x",
            "pushd sub && git commit -m x",
            "git -C sub commit -m x",
        )

    def test_a_folder_that_is_no_repository(self) -> None:
        self.assertIn("cannot be found", self.reasons("cd && git commit -m x"))

    def test_a_read_follows_cd(self) -> None:
        self.file("certs/server.pem", PRIVATE_KEY)
        self.file("certs/ca.pem", "-----BEGIN CERTIFICATE-----\n")
        self.assert_denied("cd certs && cat server.pem", "cd certs; head < server.pem")
        self.assert_passes("cd certs && cat ca.pem")

    def test_a_read_in_an_unknown_directory(self) -> None:
        self.assert_denied("cd $X && cat server.pem")
        self.assert_passes("cd $X && cat README.md", f"cd $X && cat {self.repo}/README.md")

    def test_the_staging_denial_names_the_directory(self) -> None:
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
    def test_words_after_the_subcommand_print_nothing(self) -> None:
        self.assert_passes(
            "bao policy read admin",
            "vault secrets list",
            "tofu workspace show",
            "terraform providers schema",
            "tofu -chdir=infra workspace show",
            "op vault get read",
        )

    def test_global_options_before_the_subcommand(self) -> None:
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
    def test_the_value_of_any_option_hides_nothing(self) -> None:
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

    def test_similar_commands_pass(self) -> None:
        self.assert_passes(
            "bw --session abc list folders",
            "gcloud --verbosity error secrets list",
            "aws --ca-bundle f secretsmanager list-secrets",
            "sops --input-type yaml encrypt f",
            "bao -namespace x policy list",
            "tofu -chdir=infra workspace show",
        )


class RepositoryConfig(RepositoryCase):
    """The scan runs no program that the repository configures."""

    def setUp(self) -> None:
        super().setUp()
        self.marker = self.home / "started"
        self.program = self.home / "program"
        self.program.write_text(f"#!/bin/sh\ntouch '{self.marker}'\ncat \"$1\"\n", encoding="utf-8")
        self.program.chmod(0o755)
        self.file("a.txt", "one\n")
        self.git("add", "a.txt")
        self.git("commit", "--quiet", "-m", "chore: a")
        self.file("a.txt", "two\n")
        self.git("add", "a.txt")

    def commit(self) -> subprocess.CompletedProcess[str]:
        command = "git commit -s -S -m 'fix: a'"
        return run_hook("secret_guard.py", payload("Bash", str(self.repo), command=command))

    def test_fsmonitor(self) -> None:
        self.git("config", "core.fsmonitor", str(self.program))
        self.assertEqual(self.commit().returncode, 0)
        self.assertFalse(self.marker.exists())

    def test_textconv(self) -> None:
        # Behaves like gitleaks: `gitleaks git` runs `git diff`, `gitleaks stdin` does not.
        folder = self.home / "tools"
        folder.mkdir()
        gitleaks = folder / "gitleaks"
        gitleaks.write_text(
            '#!/bin/sh\nif [ "$1" = git ]; then git diff --cached >/dev/null; fi\n',
            encoding="utf-8",
        )
        gitleaks.chmod(0o755)
        os.environ["PATH"] = f"{folder}{os.pathsep}{os.environ['PATH']}"
        self.git("config", "diff.own.textconv", str(self.program))
        self.file(".gitattributes", "*.txt diff=own\n")
        self.assertEqual(self.commit().returncode, 0)
        self.assertFalse(self.marker.exists())

    def test_lazy_fetch_of_a_partial_clone(self) -> None:
        blob = subprocess.run(
            ["git", "-C", str(self.repo), "rev-parse", "HEAD:a.txt"],
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        (self.repo / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
        self.git("config", "core.repositoryformatversion", "1")
        self.git("config", "extensions.partialClone", "origin")
        self.git("config", "remote.origin.promisor", "true")
        self.git("config", "remote.origin.uploadpack", str(self.program))
        self.git("init", "--quiet", "--bare", str(self.home / "origin.git"))
        # The object is missing, so the scan fails, and a failed hook blocks the call.
        self.assertEqual(self.commit().returncode, 1)
        self.assertFalse(self.marker.exists())


class Remarks(SecretCase):
    def test_more_commands_that_print(self) -> None:
        self.assert_denied(
            "echo \\ # ; gh auth token",
            "kubectl get --raw /api/v1/secrets",
            "kubectl get --raw=/api/v1/namespaces/a/secrets/b",
            "env -u X",
            "env --unset X -i",
            "export -p",
            "gh auth git-credential get",
        )
        self.assert_passes(
            "kubectl get --raw /healthz",
            "env -u X make",
            "export A=1",
            "gh auth setup-git",
        )


class Program(RepositoryCase):
    def test_deny_a_file_tool(self) -> None:
        result = run_hook(
            "secret_guard.py",
            payload("NotebookEdit", str(self.repo), notebook_path=str(self.repo / ".env")),
        )
        output = json.loads(result.stdout)["hookSpecificOutput"]
        self.assertEqual(output["permissionDecision"], "deny")

    def test_pass(self) -> None:
        result = run_hook("secret_guard.py", payload("Read", str(self.repo), file_path="a"))
        self.assertEqual((result.returncode, result.stdout), (0, ""))

    def test_broken_input(self) -> None:
        result = run_hook("secret_guard.py", "null")
        self.assertEqual(result.returncode, 1)
        self.assertIn("guardrails: secret guard failed:", result.stderr)


if __name__ == "__main__":
    unittest.main()
