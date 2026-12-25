---
name: code-scanning
description: "Security baseline of a public repository: CodeQL as a workflow, dependency review, the settings that belong in infrastructure code. Use when a repository becomes public or its security workflows change."
paths: ".github/workflows/codeql.yaml, .github/workflows/check.yaml, **/SECURITY.md"
license: Apache-2.0
---

# code-scanning

## Workflow files in the repository

- `.github/workflows/codeql.yaml` in every public repository.
- Triggers: push to the default branch, pull request to it, a weekly cron.
- One matrix entry per language of the repository, plus `actions`. `build-mode: none` where the language supports it, else `autobuild` (Go, Kotlin, Swift).
- Top level `permissions: contents: read`. The job adds `security-events: write`.
- A dependency review job in the check workflow, on pull requests only, fails one that adds a vulnerable dependency. It is the one check job without a task.
- `.github/workflows/scorecard.yaml`: OpenSSF Scorecard on push to the default branch and weekly, as its own workflow.
- The rules of the skill `github-actions` apply: pinned actions, timeouts.

## Settings, managed as infrastructure code

- Secret scanning and push protection on.
- Dependency graph and vulnerability alerts on. Automatic security update pull requests off: Renovate opens them.
- Private vulnerability reporting on.
- The ruleset of the default branch requires every check job and the code scanning results.

## Handling a finding

- A finding in a pull request is fixed in that pull request.
- A finding on the default branch becomes a task with a priority by severity.
- A false positive is dismissed with a written reason, never silenced in the configuration.

## Never

- Text that says how a vulnerability can be used, in an issue, a pull request, a commit or a comment, before the fix is merged.
- A query, a path or a language excluded to get a green result.
- `continue-on-error` on a scanning job.
- A security setting changed in the web interface that a resource can hold.

## Check

- The Security tab shows a completed analysis for every language of the repository.
