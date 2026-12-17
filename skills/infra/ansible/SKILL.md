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
- A handler restarts a service. A task never does.
- Versions of installed software are variables in the inventory, pinned exactly.

## Secrets

- A secret comes from the secret store at run time through a lookup.
- What the store itself needs to start comes from the environment of the user, never from a file.
- A task that handles a secret has `no_log: true`.

## Kubernetes

- Deploy a chart with `kubernetes.core.helm` from its OCI reference at a pinned `chart_version`, with `wait` and a rollback on failure.
- The `helm-diff` plugin is installed, so a run without a change reports none.

## Who does what

- An agent writes code and runs the lint, the syntax check and `--check --diff`.
- Only the user runs a playbook for real.

## Never

- A secret in the repository, also not encrypted.
- `ignore_errors: true` without a reason in a comment.
- `latest` as a version or `state: latest`.
- A task that only works on the first run.
- `become: true` on a whole play when single tasks need it.

## Check

- `ansible-lint` with the profile `production` passes.
- `ansible-playbook --syntax-check` passes for every playbook.
