---
name: repo-files
description: "The files and top-level layout a repository has. Use when creating a repository, adding a top-level file or directory, or placing a new component."
license: Apache-2.0
---

# repo-files

## Every repository

- Start from the organization's template repository, when one exists, then match this list.
- `README.md`: what it is, quick start, docs link.
- Ships skills: README and docs show plugin and CLI install for Claude Code, Codex and Antigravity.
- `CONCEPT.md`: what the product is and is not (skill `concept`).
- `LICENSE`. A private repository may have none: no SPDX lines then, `UNLICENSED` in manifests and image labels.
- `SECURITY.md`: reporting a vulnerability.
- `CONTRIBUTING.md`: set-up, checks, commit rules.
- `.editorconfig`, `.gitignore` (skill `gitignore`).
- `AGENTS.md` and `CLAUDE.md` (skill `agents-md`).
- `decisions/`, only once a record exists (skill `decisions`).
- `mise.toml`, `Taskfile.yaml`.
- `renovate.json`: extends the shared preset (skill `dependency-updates`), holds only its additions.
- `.github/workflows/`. Public: with `codeql.yaml` and `scorecard.yaml`.

## Source files

- Every source file starts with `SPDX-License-Identifier: <license of LICENSE>` as a comment of its type, after a shebang or a parser directive.
- Exempt: generated files, lockfiles, JSON, Markdown and other content, SVG and binary assets, license texts, test data, upstream code under its own license (named in `NOTICE`).
- `scripts/license_files.py` alone names the files. Checks `license-headers` and `license-spdx` read it.

## Layout with Go and web frontends

- Go at the root: `go.mod`, `cmd/`, `internal/`.
- `api/openapi.yaml`.
- Frontends in a `pnpm` workspace: `apps/<name>`.
- Shared frontend code: `packages/<name>`.
- `compose.yaml`: local environment.
- User documentation: Markdown in `docs/`, built by `apps/docs` (skill `duxt`).
- Image builds: `build/<image>/Containerfile`.
- Helm chart: `charts/<name>/`.
- Scripts: `scripts/`, tests: `tests/`.

## Never

- `.yml`, unless a tool demands it (`.navigation.yml`). The extension is `.yaml`.
- A hand-written `CHANGELOG.md`.
- Plans or task lists in the repository.
- A second place for anything placed above.

## Check

- A new top-level entry fits this list or the pull request says why.
