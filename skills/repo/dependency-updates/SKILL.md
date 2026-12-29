---
name: dependency-updates
description: "How dependencies stay current: one shared Renovate preset, small updates merge by themselves, an agent handles the rest. Use when configuring Renovate or handling an update pull request."
license: Apache-2.0
---

# dependency-updates

## Configuration

- Renovate covers everything with a version: language manifests, `mise.toml`, base images with digest, actions with hash.
- Extend the shared preset, `renovate/default.json` in the repository that ships these skills, as `github><owner>/<repo>//renovate/default`, without a ref.
- Replace other presets.
- Add only repository-specific managers and rules locally. A base image in an `ARG`: `references/base-image-arg.md`.
- A security override names its advisory in a comment. Remove it once the direct dependency ships the fix.
- The preset shortens package names in subjects to `owner/name`. Too long: set `commitMessageTopic` locally.
- Except for `generators and chart values`, patch, minor, digest and pin updates merge after required checks pass.
- Keep automerge off for `generators and chart values`. A person or agent regenerates affected files and reviews the diff before merge.
- Major updates and updates with failing checks stay open in the dependency dashboard.
- Take a release only after five days.
- A license check compares every dependency with an allow list.

## Handling an update pull request

For a pull request that stays open:

1. Read each updated version's changelog and release notes.
2. Search the repository for each changed or removed API.
3. Breaking change: fix the code in the same pull request.
4. Comment on what you read and changed.
5. Code changed: the fresh review of the skill `pull-request` first.
6. Merge with squash when every required check is green.

## Never

- Merge without reading the changelog.
- Merge a major update that the tests do not exercise, without saying so.
- Pin a version back without a linked reason.
- Ignore a new license or a new maintainer of a package. Report it.

## Check

- The comment on the pull request names the versions read and the result.
