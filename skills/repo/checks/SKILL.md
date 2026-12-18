---
name: checks
description: "How checks are cut: one task per check, all in parallel, the same tasks locally and in CI. Use when adding or changing a lint, test, format, licence or generation check."
paths: "**/Taskfile.yaml"
license: Apache-2.0
---

# checks

- Each check is its own task: `check:<name>`, for example `check:go-lint`, `check:go-test`, `check:web-lint`, `check:licences`.
- `task check` has every `check:<name>` as a dependency, so they run in parallel.
- A check only reads. A fixing task has its own name: `fmt`, `generate`.
- A generator has a check that fails when its output is stale.
- CI runs one job per check, and the job runs exactly `task check:<name>`.
- A check that needs a service starts it itself.
- A check prints what is wrong and where, then exits non-zero.
- Every repository has the checks `sign-off` (every commit of a pull request carries a `Signed-off-by` of its author), `licence-headers` (every source file carries an SPDX line, skill `repo-files`) and `licence-spdx` (that identifier is the licence in `LICENSE`).
- A `commits` check that already fails on a missing `Signed-off-by` replaces `sign-off`. A private repository without `LICENSE` has no licence checks.
- A script adds the missing headers, as the fixing task `fix:licence-headers`.

## Never

- One task or one job that runs several checks in sequence.
- Check logic that exists only in CI.
- A check that changes files.
- A check that passes when it found nothing to look at.
- A disabled or skipped check without a linked reason.

## Check

- `task check` passes before every push.
- A new check is listed in `task check` and in CI.
