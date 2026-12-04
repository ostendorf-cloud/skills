# Copyright 2026 Simon Ostendorf
# SPDX-License-Identifier: Apache-2.0
"""Tests for secret_guard.py."""

import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helper import HOOKS_DIR, bash_payload, decision, file_tool_payload, reason, run_hook

sys.path.insert(0, HOOKS_DIR)
import secret_guard  # noqa: E402

GITLEAKS_REAL_BINARY = shutil.which("gitleaks")
NO_GITLEAKS_PATH = "/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"


def git_repo() -> str:
    """A temporary repository on branch main with one commit."""
    path = tempfile.mkdtemp(prefix="secret-guard-")
    for args in (
        ["init", "-q", "-b", "main"],
        ["config", "user.email", "dev@example.com"],
        ["config", "user.name", "dev"],
        ["config", "commit.gpgsign", "false"],
    ):
        subprocess.run(["git", *args], cwd=path, check=True, capture_output=True)
    with open(os.path.join(path, "README.md"), "w", encoding="utf-8") as handle:
        handle.write("init\n")
    subprocess.run(["git", "add", "README.md"], cwd=path, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-q", "-m", "chore: init"], cwd=path, check=True, capture_output=True
    )
    return path


def stage(repo: str, name: str, content: str) -> None:
    with open(os.path.join(repo, name), "w", encoding="utf-8") as handle:
        handle.write(content)
    subprocess.run(["git", "add", name], cwd=repo, check=True, capture_output=True)


def no_gitleaks_env() -> dict:
    """An environment whose PATH cannot resolve gitleaks."""
    env = dict(os.environ)
    env["PATH"] = NO_GITLEAKS_PATH
    return env


def gitleaks_env() -> dict:
    """An environment whose PATH resolves gitleaks to the real installed binary,
    bypassing the mise shim so the test does not depend on a pinned version in cwd."""
    shim_dir = tempfile.mkdtemp(prefix="gitleaks-shim-")
    os.symlink(GITLEAKS_REAL_BINARY, os.path.join(shim_dir, "gitleaks"))
    env = dict(os.environ)
    env["PATH"] = shim_dir + ":" + env.get("PATH", "")
    return env


class SecretGuardTest(unittest.TestCase):
    def test_allows_ordinary_commands(self):
        repo = git_repo()
        for command in [
            "git status",
            "echo hello",
            "kubectl get secrets",
            "kubectl get pods -o yaml",
        ]:
            self.assertIsNone(
                decision(run_hook("secret_guard.py", bash_payload(command, repo))), command
            )

    def test_denies_commands_that_print_secrets(self):
        for command in [
            "bao kv get secret/prod/app",
            "vault read secret/data/app",
            "bws secret get my-secret",
            "bw get item my-item",
            "gh auth token",
            "tofu output database_password",
            "tofu state show module.app.resource",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_commands_that_print_secrets_with_flag_before_subcommand(self):
        for command in [
            "tofu -chdir=infra/prod output database_password",
            "tofu -chdir=infra/prod state show module.app.resource",
            "tofu -chdir=infra/prod state pull",
            "bws -o env secret get my-secret",
            "bws secret -o env get my-secret",
            "bws --profile prod secret list",
            "bw --raw get password my-item",
            "bw --session $BW_SESSION get item my-item",
            "gh auth --hostname github.com token",
            "gh auth --hostname=github.com token",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_safe_commands_with_flag_before_subcommand(self):
        for command in [
            "tofu -chdir=infra/prod plan",
            "tofu -chdir=infra/prod state list",
            "bws -o table project list",
            "bw --raw list items",
            "gh auth --hostname github.com status",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_denies_kubectl_get_secret_with_structured_output(self):
        for command in [
            "kubectl get secret db-credentials -o yaml",
            "kubectl get secrets -o json",
            "kubectl get secret db-credentials -o jsonpath={.data.password}",
            "kubectl get secret db-credentials --output=yaml",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_gh_auth_token_with_flag_before_the_noun(self):
        for command in [
            "gh --hostname example.com auth token",
            "gh --hostname=example.com auth token",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_gh_auth_git_credential(self):
        for command in [
            "gh auth git-credential get",
            "echo host=github.com | gh auth git-credential get",
            "gh auth --hostname github.com git-credential get",
            "gh --hostname github.com auth git-credential get",
            "sudo gh auth git-credential get",
            "/opt/homebrew/bin/gh auth git-credential get",
        ]:
            output = run_hook("secret_guard.py", bash_payload(command))
            self.assertEqual(decision(output), "deny", command)

    def test_gh_auth_git_credential_deny_names_what_to_do_instead(self):
        output = run_hook("secret_guard.py", bash_payload("gh auth git-credential get"))
        self.assertIn("credential helper itself", reason(output))

    def test_denies_gh_auth_status_that_shows_the_token(self):
        for command in [
            "gh auth status --show-token",
            "gh auth status -t",
            "gh auth status -at",
            "gh auth status --show-token=true",
            "gh auth status --show-token=1",
            "gh auth status -t=true",
            "gh auth status --hostname github.com -t=true",
            "gh auth status -ta",
            "gh auth status --hostname github.com --show-token",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_gh_auth_status_without_the_token(self):
        for command in [
            "gh auth status",
            "gh auth status --hostname github.com",
            "gh auth status -h github.com",
            "gh auth status --active",
            "gh auth login",
            "gh auth setup-git",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_allows_gh_auth_status_with_flag_before_the_noun(self):
        command = "gh --hostname example.com auth status"
        self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))))

    def test_denies_kubectl_get_secret_with_global_flag_before_the_verb(self):
        for command in [
            "kubectl -n default get secret db-credentials -o yaml",
            "kubectl --namespace=default get secret db-credentials -o yaml",
            "kubectl --namespace kube-system get secrets -o json",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_kubectl_reads_with_global_flag_before_the_verb(self):
        for command in [
            "kubectl -n default get secret db-credentials",
            "kubectl -n default get secrets",
            "kubectl --namespace=default get pods -o yaml",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_denies_kubectl_get_secret_in_the_resource_slash_name_form(self):
        for command in [
            "kubectl get secret/db-credentials -o yaml",
            "kubectl get secrets/db-credentials -o json",
            "kubectl get secret.v1.core/db-credentials -o yaml",
            "kubectl get secrets.v1. -o yaml",
            "kubectl -n default get secret/db-credentials -o yaml",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_kubectl_get_secret_listed_among_other_resource_types(self):
        for command in [
            "kubectl get secret,configmap -o yaml",
            "kubectl get configmap,secret -o json",
            "kubectl get configmap,secret.v1.core/db-credentials -o yaml",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_kubectl_get_secret_with_a_flag_between_the_verb_and_the_resource(self):
        for command in [
            "kubectl get -o yaml secret db-credentials",
            "kubectl get -o yaml secret/db-credentials",
            "kubectl get --output=json secrets",
            "kubectl get -n default -o yaml secret db-credentials",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_kubectl_get_for_a_resource_that_is_not_a_secret(self):
        for command in [
            "kubectl get configmap -o yaml",
            "kubectl get configmap/app-config -o yaml",
            "kubectl get configmap,pod -o json",
            "kubectl get secretproviderclass -o yaml",
            "kubectl get -o yaml configmap app-config",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_denies_kubectl_get_secret_with_a_templated_output_format(self):
        for command in [
            "kubectl get secret db-credentials -o go-template={{.data}}",
            "kubectl get secret db-credentials -o go-template-file=/tmp/secret.tpl",
            "kubectl get secret db-credentials -o template={{.data}}",
            "kubectl get secret db-credentials -o templatefile=/tmp/secret.tpl",
            "kubectl get secret db-credentials -o custom-columns=DATA:.data",
            "kubectl get secret db-credentials --output=custom-columns-file=/tmp/cols.txt",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_kubectl_get_secret_in_the_kyaml_output_format(self):
        for command in [
            "kubectl get secret db-credentials -o kyaml",
            "kubectl get secrets --output=kyaml",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_kubectl_get_secret_with_a_quoted_output_format(self):
        for command in [
            "kubectl get secret db-credentials -o 'yaml'",
            "kubectl get secret db-credentials -o 'kyaml'",
            'kubectl get secret db-credentials -o "go-template={{.data}}"',
            "kubectl get secret db-credentials --output='json'",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_a_quoted_output_format_that_prints_no_data_map(self):
        for command in [
            "kubectl get secret db-credentials -o 'name'",
            "kubectl get secret db-credentials -o 'wide'",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_allows_kubectl_get_secret_without_a_structured_output(self):
        command = "kubectl get secret db-credentials"
        self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))))

    def test_denies_gh_auth_token_called_by_absolute_path(self):
        for command in [
            "gh auth token",
            "/opt/homebrew/bin/gh auth token",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_kubectl_secret_read_called_by_absolute_path(self):
        for command in [
            "kubectl get secret db-credentials -o yaml",
            "/opt/homebrew/bin/kubectl get secret db-credentials -o yaml",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_secret_manager_read_called_by_absolute_path(self):
        for command in [
            "bws secret get my-secret",
            "/opt/homebrew/bin/bws secret get my-secret",
            "bw get password my-item",
            "/opt/homebrew/bin/bw get password my-item",
            "tofu output database_password",
            "/opt/homebrew/bin/tofu output database_password",
            "bao kv get secret/prod/app",
            "/opt/homebrew/bin/bao kv get secret/prod/app",
            "vault read secret/data/app",
            "/usr/local/bin/vault read secret/data/app",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_a_safe_secret_manager_command_called_by_absolute_path(self):
        for command in [
            "/opt/homebrew/bin/bws project list",
            "/opt/homebrew/bin/bw list items",
            "/opt/homebrew/bin/tofu plan",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_denies_a_secret_manager_read_whose_name_is_quoted(self):
        for command in [
            "bao kv get secret/prod/app",
            '"bao" kv get secret/prod/app',
            "'bao' kv get secret/prod/app",
            '"/opt/homebrew/bin/bao" kv get secret/prod/app',
            '"/opt/homebrew/bin/tofu" output database_password',
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_a_quoted_command_whose_name_only_ends_in_the_tool_name(self):
        for command in [
            '"mybao" kv get secret/prod/app',
            '"/usr/local/bin/mytofu" output database_password',
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_denies_a_secret_file_read_called_by_absolute_path(self):
        for command in [
            "cat .env",
            "/bin/cat .env",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_policed_part_whose_quoting_does_not_parse(self):
        for command in [
            'gh repo edit owner/repo --description "unclosed',
            'cat "secrets.yaml',
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_reading_a_secret_file(self):
        for command in [
            "cat .env",
            "head kubeconfig",
            "tail -f talosconfig",
            "less id_rsa",
            "grep -r password .env.production",
            "cat secrets.tfvars",
            "cat environments/prod/secrets.auto.tfvars",
            "head secrets.tfvars.json",
            "cat secrets.auto.tfvars.json",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_reading_a_configuration_tfvars_file(self):
        for command in [
            "cat nodes.tfvars",
            "head environments/prod/dns.auto.tfvars",
            "grep count terraform.tfvars",
            "cat mysecrets.tfvars",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_allows_reading_an_env_template_file(self):
        for command in [
            "cat .env.example",
            "head .env.sample",
            "tail .env.template",
            "less .env.dist",
            "grep -r PORT .env.example",
            "cat config/.env.example",
        ]:
            self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))), command)

    def test_denies_reading_an_env_example_local_file(self):
        for command in [
            "cat .env.example.local",
            "grep -r password .env.example.local",
            "cat .env.example.bak",
            "cat .env.local",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_reading_an_env_template_file_that_symlinks_to_a_real_env_file(self):
        directory = tempfile.mkdtemp(prefix="secret-guard-")
        with open(os.path.join(directory, ".env"), "w", encoding="utf-8") as handle:
            handle.write("API_KEY=value\n")
        os.symlink(os.path.join(directory, ".env"), os.path.join(directory, ".env.example"))
        self.assertEqual(
            decision(run_hook("secret_guard.py", bash_payload("cat .env.example"), cwd=directory)),
            "deny",
        )

    def test_denies_echoing_a_credential_variable(self):
        for command in [
            "echo $GH_TOKEN",
            'echo "$VAULT_TOKEN"',
            "printf '%s' ${AWS_SECRET_ACCESS_KEY}",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_grepping_the_environment_for_credentials(self):
        for command in [
            "env | grep TOKEN",
            "printenv | grep -i secret",
            "env | grep GH_TOKEN",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_printenv_of_a_credential_variable(self):
        for command in ["printenv GH_TOKEN", "printenv AWS_SECRET_ACCESS_KEY"]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_allows_printenv_of_an_ordinary_variable(self):
        self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload("printenv PATH"))))

    def test_denies_staging_a_forbidden_file(self):
        repo = git_repo()
        stage(repo, ".env", "API_KEY=value\n")
        self.assertEqual(
            decision(
                run_hook(
                    "secret_guard.py",
                    bash_payload("git commit -m 'chore: add config'", repo),
                    env=no_gitleaks_env(),
                )
            ),
            "deny",
        )

    def test_denies_staging_a_secrets_yml_file(self):
        repo = git_repo()
        stage(repo, "secrets.yml", "password: hunter2\n")
        self.assertEqual(
            decision(
                run_hook(
                    "secret_guard.py",
                    bash_payload("git commit -m 'chore: add config'", repo),
                    env=no_gitleaks_env(),
                )
            ),
            "deny",
        )

    def test_denies_staging_a_forbidden_file_through_dash_c_path(self):
        repo = git_repo()
        stage(repo, ".env", "API_KEY=value\n")
        other = tempfile.mkdtemp(prefix="secret-guard-other-")
        self.assertEqual(
            decision(
                run_hook(
                    "secret_guard.py",
                    bash_payload(f"git -C {repo} commit -m 'chore: add config'", other),
                    env=no_gitleaks_env(),
                )
            ),
            "deny",
        )

    def test_denies_staging_a_forbidden_file_for_a_commit_called_by_absolute_path(self):
        for command in [
            "git commit -m 'chore: add config'",
            "/usr/bin/git commit -m 'chore: add config'",
        ]:
            repo = git_repo()
            stage(repo, ".env", "API_KEY=value\n")
            self.assertEqual(
                decision(
                    run_hook(
                        "secret_guard.py",
                        bash_payload(command, repo),
                        env=no_gitleaks_env(),
                    )
                ),
                "deny",
                command,
            )

    def test_allows_staging_an_env_template_file(self):
        for name in [".env.example", ".env.sample", ".env.template", ".env.dist"]:
            repo = git_repo()
            stage(repo, name, "PORT=3000\n")
            self.assertIsNone(
                decision(
                    run_hook(
                        "secret_guard.py",
                        bash_payload("git commit -m 'chore: add config'", repo),
                        env=no_gitleaks_env(),
                    )
                ),
                name,
            )

    def test_denies_staging_an_env_example_local_file(self):
        for name in [".env.example.local", ".env.example.bak", ".env.local"]:
            repo = git_repo()
            stage(repo, name, "API_KEY=value\n")
            self.assertEqual(
                decision(
                    run_hook(
                        "secret_guard.py",
                        bash_payload("git commit -m 'chore: add config'", repo),
                        env=no_gitleaks_env(),
                    )
                ),
                "deny",
                name,
            )

    def test_denies_staging_an_env_template_file_holding_a_credential_pattern(self):
        repo = git_repo()
        stage(repo, ".env.example", "AWS_ACCESS_KEY_ID=AKIA" + "A" * 16 + "\n")
        self.assertEqual(
            decision(
                run_hook(
                    "secret_guard.py",
                    bash_payload("git commit -m 'chore: add config'", repo),
                    env=no_gitleaks_env(),
                )
            ),
            "deny",
        )

    def test_allows_an_ordinary_commit(self):
        repo = git_repo()
        stage(repo, "notes.md", "nothing secret here\n")
        self.assertIsNone(
            decision(
                run_hook(
                    "secret_guard.py",
                    bash_payload("git commit -m 'docs: add notes'", repo),
                    env=no_gitleaks_env(),
                )
            )
        )

    def test_falls_back_to_regex_scan_without_gitleaks(self):
        repo = git_repo()
        stage(repo, "config.yaml", "token: ghp_" + "a" * 36 + "\n")
        output = run_hook(
            "secret_guard.py",
            bash_payload("git commit -m 'feat: add config'", repo),
            env=no_gitleaks_env(),
        )
        self.assertEqual(decision(output), "deny")
        self.assertIn("config.yaml", reason(output))
        self.assertNotIn("ghp_", reason(output))

    @unittest.skipUnless(GITLEAKS_REAL_BINARY, "gitleaks is not installed on this machine")
    def test_denies_a_staged_token_found_by_gitleaks(self):
        repo = git_repo()
        # A filename outside the secret file patterns, so the gitleaks content scan is
        # what catches this, not the filename check that runs before it.
        # The header is assembled at run time so this source file itself never carries a
        # key shaped line that a scanner of the repository would report.
        header = "-----BEGIN " + "RSA PRIVATE KEY-----"
        footer = "-----END " + "RSA PRIVATE KEY-----"
        stage(
            repo,
            "deploy-notes.md",
            f"{header}\n"
            "MIIBogIBAAJBAKj34GkxFhD91assxmE1QHDAuyBbS4U8/03/vapEO9OCjF2gnXVE\n"
            "DdpnTGhNJ9KqaIaZImLjfDuxCz8xx1rhTQ0CAwEAAQ==\n"
            f"{footer}\n",
        )
        output = run_hook(
            "secret_guard.py",
            bash_payload("git commit -m 'chore: add key'", repo),
            env=gitleaks_env(),
        )
        self.assertEqual(decision(output), "deny")
        self.assertIn("deploy-notes.md", reason(output))
        self.assertNotIn(header, reason(output))

    def test_denies_a_secret_manager_read_behind_a_wrapper_prefix(self):
        for command in [
            "bao kv get secret/prod/app",
            "sudo bao kv get secret/prod/app",
            "sudo -u ci bao read secret/prod/app",
            "doas vault kv get secret/data/app",
            "env VAULT_ADDR=https://vault.example.com vault read secret/data/app",
            "mise exec -- tofu output database_password",
            "mise exec tofu@1.8 -- tofu output database_password",
            "nice -n 10 tofu state show module.app.resource",
            "nohup tofu state pull",
            "time bao kv get secret/prod/app",
            "sudo /opt/homebrew/bin/bao kv get secret/prod/app",
            "mise exec -- tofu -chdir=infra/prod output database_password",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_bws_secret_read_behind_a_wrapper_prefix(self):
        for command in [
            "bws secret get my-secret",
            "sudo bws secret get my-secret",
            "env BWS_ACCESS_TOKEN=x bws secret list",
            "mise exec -- bws -o env secret get my-secret",
            "nice -n 10 bws secret -o env list",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_bw_item_read_behind_a_wrapper_prefix(self):
        for command in [
            "bw get password my-item",
            "sudo bw get password my-item",
            "mise exec -- bw --raw get password my-item",
            "nice -n 10 bw get item my-item",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_gh_auth_token_behind_a_wrapper_prefix(self):
        for command in [
            "gh auth token",
            "sudo gh auth token",
            "doas gh auth token",
            "env GH_HOST=github.example.com gh auth token",
            "mise exec -- gh auth token",
            "nice -n 10 gh auth --hostname github.com token",
            "time gh auth token",
            "sudo /opt/homebrew/bin/gh auth token",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_kubectl_secret_read_behind_a_wrapper_prefix(self):
        for command in [
            "kubectl get secret db-credentials -o yaml",
            "sudo kubectl get secret db-credentials -o yaml",
            "sudo -u ci kubectl get secrets -o json",
            "env KUBECONFIG=/srv/kubeconfig kubectl get secret db-credentials -o yaml",
            "mise exec -- kubectl get secret db-credentials -o yaml",
            "mise exec kubectl@1.31 -- kubectl get secret db-credentials --output=yaml",
            "nice -n 10 kubectl -n default get secret db-credentials -o yaml",
            "sudo /opt/homebrew/bin/kubectl get secret db-credentials -o yaml",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_a_secret_file_read_behind_a_wrapper_prefix(self):
        for command in [
            "cat .env",
            "sudo cat .env",
            "sudo -u ci head kubeconfig",
            "doas tail -f talosconfig",
            "env LC_ALL=C less id_rsa",
            "mise exec -- cat secrets.tfvars",
            "nice -n 10 grep -r password .env.production",
            "sudo /bin/cat .env",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_echoing_a_credential_variable_behind_a_wrapper_prefix(self):
        for command in [
            "echo $GH_TOKEN",
            "sudo echo $GH_TOKEN",
            "mise exec -- echo $AWS_SECRET_ACCESS_KEY",
            "nice -n 10 printf '%s' $GH_TOKEN",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_printenv_of_a_credential_variable_behind_a_wrapper_prefix(self):
        for command in [
            "printenv GH_TOKEN",
            "sudo printenv GH_TOKEN",
            "mise exec -- printenv GH_TOKEN",
            "nice -n 10 printenv AWS_SECRET_ACCESS_KEY",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_an_environment_credential_grep_behind_a_wrapper_prefix(self):
        for command in [
            "env | grep TOKEN",
            "sudo env | grep TOKEN",
            "mise exec -- printenv | grep SECRET",
        ]:
            self.assertEqual(
                decision(run_hook("secret_guard.py", bash_payload(command))), "deny", command
            )

    def test_denies_an_unparseable_policed_part_behind_a_wrapper_prefix(self):
        for command in [
            'cat "secrets.yaml',
            'sudo cat "secrets.yaml',
            'mise exec -- cat "secrets.yaml',
        ]:
            output = run_hook("secret_guard.py", bash_payload(command))
            self.assertEqual(decision(output), "deny", command)
            self.assertIn("quoting", reason(output), command)

    def test_denies_a_forbidden_staged_file_behind_a_wrapped_commit(self):
        for prefix in [
            "",
            "sudo ",
            "sudo -u ci ",
            "doas ",
            "env GIT_AUTHOR_NAME=ci ",
            "mise exec -- ",
            "mise exec git@2.47 -- ",
            "nice -n 10 ",
            "nohup ",
            "time ",
            "sudo /usr/bin/",
        ]:
            repo = git_repo()
            stage(repo, ".env", "API_KEY=value\n")
            command = f"{prefix}git commit -m 'chore: add config'"
            self.assertEqual(
                decision(
                    run_hook(
                        "secret_guard.py",
                        bash_payload(command, repo),
                        env=no_gitleaks_env(),
                    )
                ),
                "deny",
                command,
            )

    def test_denies_a_staged_credential_behind_a_wrapped_commit(self):
        for prefix in ["", "sudo ", "mise exec -- ", "nice -n 10 "]:
            repo = git_repo()
            stage(repo, "config.yaml", "token: ghp_" + "a" * 36 + "\n")
            command = f"{prefix}git commit -m 'feat: add config'"
            output = run_hook(
                "secret_guard.py",
                bash_payload(command, repo),
                env=no_gitleaks_env(),
            )
            self.assertEqual(decision(output), "deny", command)
            self.assertIn("config.yaml", reason(output), command)
            self.assertNotIn("ghp_", reason(output), command)

    def test_allows_an_ordinary_commit_behind_a_wrapper_prefix(self):
        for prefix in ["", "sudo ", "mise exec -- ", "nice -n 10 ", "env GIT_AUTHOR_NAME=ci "]:
            repo = git_repo()
            stage(repo, "notes.md", "nothing secret here\n")
            command = f"{prefix}git commit -m 'docs: add notes'"
            self.assertIsNone(
                decision(
                    run_hook(
                        "secret_guard.py",
                        bash_payload(command, repo),
                        env=no_gitleaks_env(),
                    )
                ),
                command,
            )

    def test_allows_safe_commands_behind_a_wrapper_prefix(self):
        repo = git_repo()
        for command in [
            "sudo git status",
            "sudo kubectl get secrets",
            "sudo kubectl get pods -o yaml",
            "sudo -u ci bws project list",
            "doas bw list items",
            "env TF_IN_AUTOMATION=1 tofu plan",
            "mise exec -- tofu state list",
            "mise exec -- gh auth status",
            "nice -n 10 cat README.md",
            "nohup printenv HOME",
            "time echo hello",
            "sudo cat terraform.tfvars",
        ]:
            self.assertIsNone(
                decision(run_hook("secret_guard.py", bash_payload(command, repo))), command
            )

    def test_allows_a_secret_read_behind_an_unlisted_wrapper(self):
        command = "timeout 5 bao kv get secret/prod/app"
        self.assertIsNone(decision(run_hook("secret_guard.py", bash_payload(command))))

    def test_denies_a_read_of_a_secret_file(self):
        self.assertEqual(
            decision(run_hook("secret_guard.py", file_tool_payload("Read", "/repo/.env"))),
            "deny",
        )

    def test_allows_a_read_of_an_env_template_file(self):
        self.assertIsNone(
            decision(run_hook("secret_guard.py", file_tool_payload("Read", "/repo/.env.example")))
        )

    def test_denies_an_edit_of_a_secret_file(self):
        self.assertEqual(
            decision(
                run_hook("secret_guard.py", file_tool_payload("Edit", "/repo/.env.production"))
            ),
            "deny",
        )

    def test_allows_a_write_of_an_env_template_file(self):
        self.assertIsNone(
            decision(run_hook("secret_guard.py", file_tool_payload("Write", "/repo/.env.example")))
        )

    def test_denies_a_read_of_an_env_template_file_that_symlinks_to_a_real_env_file(self):
        directory = tempfile.mkdtemp(prefix="secret-guard-")
        with open(os.path.join(directory, ".env"), "w", encoding="utf-8") as handle:
            handle.write("API_KEY=value\n")
        link = os.path.join(directory, ".env.example")
        os.symlink(os.path.join(directory, ".env"), link)
        self.assertEqual(
            decision(run_hook("secret_guard.py", file_tool_payload("Read", link))),
            "deny",
        )

    def test_ignores_a_file_tool_payload_with_no_path(self):
        payload = {"hook_event_name": "PreToolUse", "tool_name": "Read", "tool_input": {}}
        self.assertIsNone(decision(run_hook("secret_guard.py", payload)))


def added_line_diff(line: str, path: str = "modules/helm/main.tf") -> str:
    """A one line unified diff that adds line to path."""
    return f"--- a/{path}\n+++ b/{path}\n@@ -0,0 +1,1 @@\n+{line}\n"


# Vendor fixtures are assembled at run time so this source file never carries a
# credential shaped line that a scanner of the repository would report.
VENDOR_CREDENTIAL_LINES = {
    "private key header": "-----BEGIN " + "RSA PRIVATE KEY-----",
    "aws access key id": "AWS_ACCESS_KEY_ID=AKIA" + "A" * 16,
    "github token": "token: ghp_" + "a" * 36,
    "github fine grained token": "GH_TOKEN=github_pat_" + "a" * 30,
    "slack token": "SLACK=xoxb-" + "1" * 12,
    "google api key": "key: AIza" + "a" * 35,
}

# Literals that look like a real secret, assembled at run time like the vendor fixtures.
HIGH_ENTROPY = "Zx8fQ2Lm" + "P9vT3kRa"
BOUNDARY_LITERAL = "aB3dE6gH" + "9jK2mN5p"
HYPHENATED_LITERAL = "Zx8f-Q2Lm" + "-P9vT-3kRa"
UPPER_CASE_NAME = "Oauth2-Proxy" + "-Credentials"
DOLLAR_MIXED_LITERAL = "$Tq7wXk9p" + "Lm2vRz4b"
LOWERCASE_UUID = "3f2a9c1e-" + "7b4d-4e8a-" + "9c2f-1a2b3c4d5e6f"
DOTTED_HEX_PAIR = "a1b2c3" + "d4e5f6." + "a7b8c9" + "d0e1f2"
UNDERSCORE_HEX_TOKEN = "tok_" + "3f2a9c1e" + "7b4d4e8a-prod"

# Lines the generic pattern used to deny although they hold no secret value.
GENERIC_LINES_ALLOWED = {
    "secret name in a local": 'longhorn_backup_secret = "longhorn-backup-target"',
    "secret name opencloud": 'opencloud_secret = "opencloud-secrets"',
    "secret name oauth2 proxy": 'client_secret = "oauth2-proxy-credentials"',
    "secret name profilarr": 'profilarr_secret = "profilarr-env"',
    "secret name with a dot": 'token_secret = "app.example-credentials"',
    "secret name with a slash": 'vault_secret = "secret/data/prod/app"',
    "helm template placeholder": 'OC_JWT_SECRET = "{{ .jwt }}"',
    "shell variable expansion": 'password = "${DATABASE_PASSWORD}"',
    "bare shell variable": 'api_key: "$API_KEY_FROM_THE_ENVIRONMENT"',
    "bare shell variable with a digit": 'password = "$DB_PASSWORD_V2_FROM_ENV"',
    "secret name with a digit in a word": 'db_secret = "postgres16-credentials"',
    "command substitution": '-d client_secret="$(bao kv get -field=client_secret secret/app)"',
    "command substitution single quotes": "token = '$(cat /run/secrets/token_file)'",
    "short literal": 'password = "hunter2"',
    "fifteen character mixed literal": f'password = "{HIGH_ENTROPY[:-1]}"',
    "long literal without a digit": 'password = "correcthorsebatterystaple"',
    "long literal without a letter": 'token = "1234567890123456"',
}

# Lines that stay denied: a quoted high entropy literal, and every vendor format.
GENERIC_LINES_DENIED = {
    "mixed literal with equals": f'password = "{HIGH_ENTROPY}"',
    "mixed literal with colon": f"api_key: '{HIGH_ENTROPY}'",
    "mixed literal after secret": f'client_secret = "{HIGH_ENTROPY}"',
    "mixed literal after token": f'auth_token="{HIGH_ENTROPY}"',
    "mixed literal after api-key": f'api-key = "{HIGH_ENTROPY}"',
    "sixteen character boundary": f'password = "{BOUNDARY_LITERAL}"',
    "name shaped with a long digit run": 'token = "build-12345678-abcdefg"',
    "name shaped with upper case": f'secret = "{UPPER_CASE_NAME}"',
    "hyphenated high entropy literal in upper case": f'password = "{HYPHENATED_LITERAL}"',
    "second match after an allowed name": (
        f'secret = "opencloud-secrets", token = "{HIGH_ENTROPY}"'
    ),
    "placeholder prefix inside the value": f'password = "abc${{x}}{HIGH_ENTROPY}"',
    "dollar prefixed mixed case literal": f'password = "{DOLLAR_MIXED_LITERAL}"',
    "lowercase uuid": f'api_key = "{LOWERCASE_UUID}"',
    "dotted lowercase hex key": f'token = "{DOTTED_HEX_PAIR}"',
    "underscored token with a hex segment": f'token = "{UNDERSCORE_HEX_TOKEN}"',
}


class ScanDiffTest(unittest.TestCase):
    def test_allows_names_placeholders_and_substitutions_after_a_credential_word(self):
        for name, line in GENERIC_LINES_ALLOWED.items():
            with self.subTest(name):
                self.assertIsNone(secret_guard.scan_diff(added_line_diff(line)), line)

    def test_denies_a_quoted_high_entropy_literal_after_a_credential_word(self):
        for name, line in GENERIC_LINES_DENIED.items():
            with self.subTest(name):
                result = secret_guard.scan_diff(added_line_diff(line))
                self.assertIsNotNone(result, line)
                self.assertIn("modules/helm/main.tf:1", result)

    def test_denies_every_vendor_format(self):
        for name, line in VENDOR_CREDENTIAL_LINES.items():
            with self.subTest(name):
                self.assertIsNotNone(secret_guard.scan_diff(added_line_diff(line)), name)

    def test_denies_a_vendor_format_next_to_an_allowed_reference_name(self):
        line = 'secret = "opencloud-secrets" # ' + "AKIA" + "A" * 16
        self.assertIsNotNone(secret_guard.scan_diff(added_line_diff(line)))

    def test_reports_the_line_of_the_literal_not_of_the_names(self):
        diff = (
            "--- a/modules/helm/main.tf\n"
            "+++ b/modules/helm/main.tf\n"
            "@@ -0,0 +1,3 @@\n"
            '+longhorn_backup_secret = "longhorn-backup-target"\n'
            '+OC_JWT_SECRET = "{{ .jwt }}"\n'
            f'+password = "{HIGH_ENTROPY}"\n'
        )
        self.assertIn("modules/helm/main.tf:3", secret_guard.scan_diff(diff))

    def test_never_prints_the_matched_value(self):
        result = secret_guard.scan_diff(added_line_diff(f'password = "{HIGH_ENTROPY}"'))
        self.assertNotIn(HIGH_ENTROPY, result)

    def test_denies_a_staged_literal_and_allows_a_staged_reference_name_end_to_end(self):
        cases = {
            f'password = "{HIGH_ENTROPY}"\n': "deny",
            'longhorn_backup_secret = "longhorn-backup-target"\n': None,
        }
        for content, expected in cases.items():
            with self.subTest(content):
                repo = git_repo()
                stage(repo, "main.tf", content)
                output = run_hook(
                    "secret_guard.py",
                    bash_payload("git commit -m 'feat: add module'", repo),
                    env=no_gitleaks_env(),
                )
                self.assertEqual(decision(output), expected)


if __name__ == "__main__":
    unittest.main()
