---
name: dependency-updates
description: "How dependencies stay current: one shared Renovate preset, small updates merge by themselves, an agent handles the rest. Use when configuring Renovate or handling an update pull request."
license: Apache-2.0
---

# dependency-updates

## Configuration

- Renovate covers everything with a version: language manifests, `mise.toml`, base images with digest, actions with hash.
- The shared preset is `renovate/default.json` in the repository that ships these skills. Extend it as `github><owner>/<repo>//renovate/default`, without a ref.
- Every repository extends only this preset. Replace any other.
- Only its own managers and rules are added locally. A base image in an `ARG`: `references/base-image-arg.md`.
- A security override names its advisory in a comment. Remove it once the direct dependency ships the fix.
- The preset shortens package names in subjects to `owner/name`. Too long: set `commitMessageTopic` locally.
- Patch, minor, digest and pin updates merge by themselves once the required checks pass.
- Major updates and updates with failing checks stay open in the dependency dashboard.
- A release is taken only after it is some days old.
- A license check compares every dependency with an allow list.

## Handling an update pull request

For a pull request that stays open:

1. Read the changelog and the release notes of every updated version.
2. Search the repository for each changed or removed API.
3. Breaking change: fix the code in the same pull request.
4. Write what you read and what you changed as a comment.
5. Code changed: the fresh review of the skill `pull-request` first.
6. Merge with squash when every required check is green.

## Never

- Merge without reading the changelog.
- Merge a major update that the tests do not exercise, without saying so.
- Pin a version back without a linked reason.
- Ignore a new license or a new maintainer of a package. Report it.

## Check

- The comment on the pull request names the versions read and the result.
