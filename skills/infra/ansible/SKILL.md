---
name: ansible
description: "Rules for Ansible in an infrastructure repository: layout, pinned collections, idempotent tasks, secrets, lint, who runs a playbook. Use when writing or changing a playbook, a role, an inventory or a variable file."
paths: "ansible/**, **/ansible.cfg, **/playbooks/**/*.yaml, **/roles/**/tasks/**, **/group_vars/**, **/host_vars/**"
license: Apache-2.0
---

# ansible

## Layout

- Under `ansible/`: `ansible.cfg`, `inventory/`, `group_vars/`, `host_vars/`, `playbooks/`, `roles/`, `collections/requirements.yaml`.
- `ansible-core` and `ansible-lint` come from `mise.toml`.
- Every collection and role in `requirements.yaml` has an exact version or tag.
- Prefer an official collection over an own role.

## Tasks

- Fully qualified module names: `ansible.builtin.copy`.
- Every task and play has a name.
- `state` is written out.
- A module over `command` or `shell`. When a command is needed: `changed_when` and `creates` or a check first.
- A second run of a playbook reports `changed=0`.
- Variables of a role start with the role name.
- Only a handler restarts a service.
- Versions of installed software are variables in the inventory, pinned exactly.

## Secrets

- Recommend the secret store, read at run time by lookup. The project may choose files encrypted with SOPS or Ansible Vault.
- What the store or decryption needs comes from the user's environment, never from the repository.
- A task that handles a secret has `no_log: true`.

## Kubernetes

- Deploy a chart with `kubernetes.core.helm` from its OCI reference at a pinned `chart_version`, with `wait` and a rollback on failure.
- Install the `helm-diff` plugin, so an unchanged run reports none.

## Who does what

- An agent writes code and runs the lint, the syntax check and `--check --diff`.
- Only the user runs a playbook for real.

## Never

- A secret in plain text in the repository.
- `ignore_errors: true` without a reason in a comment.
- `latest` as a version or `state: latest`.
- A task that only works on the first run.
- `become: true` on a whole play when single tasks need it.

## Check

- `ansible-lint` with the profile `production` passes.
- `ansible-playbook --syntax-check` passes for every playbook.
