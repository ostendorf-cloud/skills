---
name: checks
description: "How checks are cut: one task per check, all in parallel, the same tasks locally and in CI. Use when adding or changing a lint, test, format, license or generation check."
paths: "**/Taskfile.yaml"
license: Apache-2.0
---

# checks

- Each check is its own task: `check:<name>`, for example `check:go-lint`.
- `task check` depends on every `check:<name>`, so they run in parallel.
- A check only reads. A fixing task has its own name: `fmt`, `generate`.
- A generator has a check that fails when its output is stale.
- A value held in two places has a test that compares them.
- CI runs one job per check, exactly `task check:<name>`.
- A check that needs a service starts it itself.
- A test that runs Git first removes every inherited `GIT_*` variable, also for the programs it tests.
- A check prints what is wrong and where, then exits non-zero.
- Every repository has the checks `commit-subjects` (Conventional Commit subject), `commit-signoff` (a `Signed-off-by` line) and `commit-signatures` (verified by GitHub), for every commit of a pull request, plus `license-headers` (every source file carries an SPDX line, skill `repo-files`) and `license-spdx` (that identifier is the license in `LICENSE`).
- Every repository has the check `spelling`: English text uses American spelling. `scripts/check_spelling.py` is the same everywhere except its exempt paths. No fix mode.
- Every repository has the check `wording`: prose has none of the patterns of skill `writing` that a script finds. `scripts/check_wording.py`, kept like the spelling script.
- A private repository without `LICENSE` has no license checks.
- Every repository with workflows has the check `actions-lint`: it runs `actionlint`. `mise.toml` pins `shellcheck` too, else `actionlint` skips the `run` blocks silently.
- Go checks: `references/go.md`.
- A check that runs a container engine has tests without one: `references/containers.md`.
- `fix:license-headers` adds the missing headers.

## Never

- A check that passes when it found nothing to look at.
- A disabled or skipped check without a linked reason.

## Check

- `task check` passes before every push.
