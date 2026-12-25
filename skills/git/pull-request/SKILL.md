---
name: pull-request
description: "How a pull request is built, reviewed and merged by an agent: one feature, fresh review, squash when green. Use when opening, updating or merging a pull request."
license: Apache-2.0
---

# pull-request

## Build

- Branch `<type>/<short-name>` from the current default branch.
- One feature per pull request.
- A feature changes every component `AGENTS.md` names, such as API, documentation, tests. The description says why one is left out.
- A bug fix brings a test that fails without it.
- The title follows the skill `commit`: no `#<number>`.
- Description: what, why, how it was tested. A task link is its full URL. A changed public interface: `compatibility`.
- Run `task check` before every push.
- Update a branch: rebase onto the base, then `git push --force-with-lease`. Use `gh pr update-branch` only with `--rebase`.

## Review

- A fresh session without the build context reads the diff and reports findings.
- German in the diff: first read `references/german.md` of skill `writing`.
- Fix every finding. Then that session looks again.

## Merge

- Only when no finding is open and every required check is green, or skipped because the affected-checks job succeeded without listing it.
- Squash with the subject `<title> (#<pull request number>)` and your own body. The body keeps a `BREAKING CHANGE:` footer and ends with the `Signed-off-by:` of the user.
- Pin the merge to the reviewed head commit.
- Delete the branch.

## Never

- Push to the default branch.
- Merge the base into a branch.
- Force push with plain `--force`, or force push the default branch.
- Merge your pull request without the fresh review.
- Merge with a red, pending or otherwise skipped required check.
- A pull request that mixes a feature with unrelated clean-up.
- An AI attribution line in title, description or merge commit.
- Rerun a failed check until it passes. Find the cause.

## Check

- After the merge the default branch is green.
