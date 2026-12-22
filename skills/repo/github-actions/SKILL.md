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
- Checkout uses `persist-credentials: false`.
- Tools come from `mise.toml` through the mise action.
- One written-out job per check, named like the check. It runs only `task check:<name>`. Exception: the dependency review of the skill `code-scanning`.
- A first job computes the affected checks. A check job runs when that job lists the check or did not succeed: its `if` starts with `!cancelled() &&`.
- Every check job is a required status of the default branch, set in infrastructure code. A new check comes with that change.
- An event value, such as a title or branch name, reaches a script through `env`, never through `${{ }}` inside `run`.
- A variable or secret several repositories share is set on the organization, any other on the repository.
- A comment at the top and the Reference list every variable and secret a workflow reads: name, kind, content, where set.

## Never

- `pull_request_target`.
- A matrix for check jobs. An aggregate job that only collects results.
- `paths` on the trigger of a workflow with a required job.
- A secret in a job running fork code.
- `permissions: write-all`.
- Workflow logic a task could hold.
- `continue-on-error` on a check.
- A secret stored as a variable.

## Check

- The pull request shows each check as its own job.
