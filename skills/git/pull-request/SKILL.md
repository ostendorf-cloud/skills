---
name: pull-request
description: "How a pull request is built, reviewed and merged by an agent: one feature, fresh review, squash when green. Use when opening, updating or merging a pull request."
license: Apache-2.0
---

# pull-request

## Build

- Branch `<type>/<short-name>` from the current default branch.
- One feature per pull request.
- A feature changes every component the repository has, for example app, API, command line tool, documentation in every language, landing page, tests. The description says why one is left out. `AGENTS.md` names the components.
- A bug fix brings a test that fails without the fix.
- The title is the squash commit subject and follows the skill `commit`.
- Description: what, why, how it was tested.
- Run `task check` before every push.
- Update a branch by rebasing it onto the base and pushing with `git push --force-with-lease`. Use `gh pr update-branch` only with `--rebase`.
- After a rebase every commit is still signed and signed off.

## Review

- A fresh session without the build context reads the diff and reports findings.
- Fix every finding. Then the fresh session looks again.

## Merge

- Only when no finding is open and every required check is green, or skipped because the affected-checks job succeeded without listing it.
- Squash. Pass subject and body yourself. The body ends with the `Signed-off-by:` of the user.
- Pin the merge to the reviewed head commit.
- Delete the branch.

## Never

- Push to the default branch.
- Merge the base into a branch.
- Force push with plain `--force`, or force push the default branch.
- Merge your own pull request without the fresh review.
- Merge with a red, pending or otherwise skipped required check.
- A pull request that mixes a feature with unrelated clean-up.
- An AI attribution line in title, description or merge commit.
- Rerun a failed check until it passes. Find the cause.

## Check

- After the merge the default branch is green.
