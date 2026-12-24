---
name: commit
description: "Rules for a commit: Conventional Commit, signed, signed off, no AI attribution. Use before every commit."
license: Apache-2.0
---

# commit

- Format: `type(scope): subject`. The scope is optional.
- Types: `feat`, `fix`, `docs`, `test`, `refactor`, `perf`, `build`, `ci`, `chore`, `revert`.
- Subject: imperative, max 72 characters, no full stop. A blank line follows.
- A subject holds no `#<digits>` and does not end with a number in brackets. Only a squash subject does: `pull-request`.
- A breaking change has `!` after the type or scope and a `BREAKING CHANGE:` footer with the steps to take. What counts as one: `compatibility`.
- A revert: `revert: <subject of the reverted commit>`, without its `(#<number>)`. The body names the commit hash.
- The body says why. The diff says what.
- Every commit is cryptographically signed.
- Every commit has `Signed-off-by:` with the git identity of the user: `git commit -s`.
- CI fails a pull request with a commit whose subject is not a Conventional Commit (job `commit-subjects`), that lacks the sign-off (job `commit-signoff`) or that GitHub does not report as verified (job `commit-signatures`).
- A commit is one change that builds and passes the checks on its own.
- After a rebase or any history edit: check signature and sign-off again.

## Never

- A `Co-Authored-By` trailer for an AI. A "generated with" line.
- `--no-verify`, `--no-gpg-sign`.
- A commit on the default branch.
- `git add -A` or `git add .`.
- A secret, a key or a local settings file in a commit.
- Unrelated changes in one commit.

## Check

- `git log -1 --show-signature` shows a good signature and the sign-off.
