---
name: openbao
description: "Rules for the secret store OpenBao: how secret engines are named and mounted, what a secret holds, policies, logins. Use when adding a mount, a secret path, a policy or a login, or when code reads a secret."
paths: "**/openbao/**, **/*.hcl"
license: Apache-2.0
---

# openbao

## Mounts

- A secret engine is mounted at `<domain>/<topic>`, for example `hetzner.cloud/api-tokens`, `github.com/apps`, `example.org/ips`.
- The domain is the registrable domain of the service the secret belongs to, in lower case.
- Things of the own infrastructure use the own infrastructure domain. Things of an own product use the domain of the product.
- The topic is a plural noun in kebab-case that says what kind of thing lies there: `api-tokens`, `apps`, `certificates`, `ips`, `runners`.
- One engine per topic. Static values use KV version 2.
- A value that is not secret but shared between tools lies there too, for example an address.

## Secrets

- The path inside a mount names the one who uses the secret or the thing it belongs to: `hetzner.cloud/api-tokens/infrastructure`, `example.org/runners/<host>`.
- One secret is one credential. Its keys are snake_case and named in the documentation.
- A secret carries custom metadata `owner` and `rotation`.
- Mounts, policies and logins are code. Values are written by a person or by a tool that created them, never committed.

## Policies and logins

- One policy per reader, named after the reader. It grants `read` on exact mounts or paths, never a wildcard over mounts.
- A reader is a workload or a tool, with its own login.
- A machine login has a short token lifetime.
- The root token is revoked after the first setup.

## Never

- A mount named `secret`, `kv` or after a team.
- A secret in a path of another service's domain.
- A value in a variable default, a log line or a plan output.
- A policy with `path "*"` outside the one admin policy.

## Check

- Every mount in code matches `<domain>/<topic>`.
- Every reader has exactly one policy, and every policy has a reader.
