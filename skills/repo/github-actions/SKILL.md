---
name: github-actions
description: "Rules for GitHub Actions workflows: pinned actions, minimal permissions, one written-out job per check. Use when writing or changing a workflow."
paths: ".github/workflows/**"
license: Apache-2.0
---

# github-actions

- File extension `.yaml`.
- Every action is pinned to a full commit hash, version as a comment: `uses: owner/action@<hash> # v1.2.3`.
- `permissions: contents: read` at the top. A job adds only what it needs.
- `concurrency` cancels only superseded pull request runs. In a check or scan workflow, the group of a push to the default branch holds the commit SHA. Release workflows keep a fixed group.
- Every job has `timeout-minutes`.
- Public repository: hosted runner. Private: the user's own runner, its label listed in `.github/actionlint.yaml` under `self-hosted-runner.labels`.
- Checkout uses `persist-credentials: false`.
- Tools come from `mise.toml` through the mise action.
- One written-out job per check, named like the check. It runs only `task check:<name>`. Exception: the dependency review of the skill `code-scanning`.
- A first job computes the affected checks from a map: `references/affected-checks.md`. A check job runs when that job lists the check or did not succeed: its `if` starts with `!cancelled() &&`.
- Infrastructure code makes every check job a required status of the default branch, also a new one.
- An event value (title, branch name) reaches a script through `env`, never through `${{ }}` inside `run`.
- A variable or secret shared by repositories is set on the organization, else on the repository.
- A top comment and the Reference list every variable and secret a workflow reads: name, kind, content, where set.

## Never

- `pull_request_target`.
- A matrix for check jobs. An aggregate job that only collects results.
- `paths` on the trigger of a workflow with a required job.
- A secret in a job running fork code.
- `continue-on-error` on a check or scan.
- A secret stored as a variable.

## Check

- The pull request shows each check as its own job.
