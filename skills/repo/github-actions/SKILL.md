---
name: github-actions
description: "Rules for GitHub Actions workflows: pinned actions, minimal permissions, one job per check, one required status. Use when writing or changing a workflow."
paths: ".github/workflows/**"
license: Apache-2.0
---

# github-actions

- File extension `.yaml`.
- Every action is pinned to a full commit hash with the version as a comment: `uses: owner/action@<hash> # v1.2.3`.
- `permissions: contents: read` at the top. A job adds only what it needs.
- `concurrency` cancels a superseded run of the same ref.
- Every job has `timeout-minutes`.
- Checkout uses `persist-credentials: false`.
- Tools come from `mise.toml` through the mise action.
- One job per check. The job runs `task check:<name>` and nothing else.
- A first job computes the affected checks. A check job has an `if` on its result.
- One job `all` needs every check job, runs `if: always()` and fails unless each result is success or skipped. It is the only required status.
- A value from an event, such as a title or a branch name, reaches a script through `env`, never through `${{ }}` inside `run`.

## Never

- `pull_request_target`.
- `paths` on the trigger of the workflow with the required job.
- A secret in a job that runs code of a fork.
- An action pinned to a tag or a branch.
- `permissions: write-all`.
- Logic in a workflow that a task could hold.
- `continue-on-error` on a check.

## Check

- The workflow run of the pull request shows each check as its own job.
