---
name: openbao
description: "Rules for the secret store OpenBao: how mounts and paths are named, what a secret holds, policies, logins. Use when adding a mount, a secret path, a policy or a login, or when code reads a secret."
paths: "**/openbao/**, **/*.hcl"
license: Apache-2.0
---

# openbao

## Mounts and paths

- Every secret lies at `<where it is valid>/<kind>/<account there>/<who uses it>`, for example `hetzner.cloud/api-tokens/admin@example.com/nas.example.com`. Read `references/naming.md` before naming one.
- The first two parts are the mount, the rest is the path.
- The kind is a plural noun in kebab-case, the word of the provider. Never a collective word: `logins`, `secrets`, `credentials`, `tokens`.
- Static values use KV version 2.
- A shared value that is not secret follows the same schema.

## Secrets

- One secret is one credential, and every user has its own.
- Where the provider allows only one, it lies at the path of the one who rotates it. The others get `read` on that path. Never a copy.
- Fields say what they hold: `token`, `username` and `password`. Never `value`, `key` or `secret` alone.
- What describes a secret is custom metadata, not a field: `owner`, `rotation`, `permissions`, `account_id`.
- Mounts, policies and logins are code, values never committed.
- By hand only what a third party issues. Generate the rest in code: skill `opentofu`.

## Policies and logins

- One policy per reader, named after the reader. It grants `read` on exact mounts or paths, never a wildcard over mounts.
- A reader is a workload or a tool, with its own login.
- A machine login has a short token lifetime.
- The root token is revoked after the first setup.

## Never

- A mount named `secret`, `kv` or after a team.
- A value in a variable default, a log line or a plan output.
- A policy with `path "*"` outside the one admin policy.

## Check

- Every mount in code passes the precondition in `references/mount-check.md`.
- Every reader has exactly one policy, and every policy has a reader.
