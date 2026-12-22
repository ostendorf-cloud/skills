---
name: repo-files
description: "The files and top-level layout a repository has. Use when creating a repository, adding a top-level file or directory, or placing a new component."
license: Apache-2.0
---

# repo-files

## Every repository

- `README.md`: what it is, quick start, link to the documentation. Nothing more.
- `CONCEPT.md`: what the product is and is not (skill `concept`).
- `LICENSE`.
- `SECURITY.md`: how to report a vulnerability.
- `CONTRIBUTING.md`: set-up, checks, commit rules.
- `.editorconfig`, `.gitignore` (skill `gitignore`).
- `AGENTS.md` and `CLAUDE.md` (skill `agents-md`).
- `decisions/`, only once a record exists (skill `decisions`).
- `mise.toml`, `Taskfile.yaml`.
- `renovate.json`: extends the shared preset (skill `dependency-updates`) and holds only its own additions.
- `.github/workflows/`. Public: with `codeql.yaml`.

## Source files

- Every source file starts with `SPDX-License-Identifier: <license of LICENSE>` as a comment of its type, after a shebang or a parser directive.
- Exempt: generated files, lockfiles, JSON, Markdown and other content, SVG and binary assets, license texts, test data, upstream code under its own license (named in `NOTICE`).
- One script, `scripts/license_files.py`, names the files. The checks `license-headers` and `license-spdx` read it.

## Layout with Go and web frontends

- Go at the root: `go.mod`, `cmd/`, `internal/`.
- `api/openapi.yaml`.
- Frontends in a `pnpm` workspace: `apps/<name>`.
- Shared frontend code: `packages/<name>`, for example the generated `packages/api-client`.
- `compose.yaml` for the local environment.
- User documentation as Markdown in `docs/`, built by the app in `apps/docs` (skill `duxt`).
- Image builds: `build/<image>/Containerfile`.
- Helm chart: `charts/<name>/`.
- Scripts: `scripts/`, their tests in `tests/`.
- One `Taskfile.yaml` and one `mise.toml` for everything.

## Never

- `.yml`. The extension is `.yaml`.
- A hand-written `CHANGELOG.md`. Release notes come from the commits.
- Plans or task lists in the repository.
- Generated output committed without a check that it is current.
- A second place for a thing that has a place above.

## Check

- A new top-level entry fits this list or has a reason in the pull request.
