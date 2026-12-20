---
name: releases
description: "How a release is cut with release-me: version from the commits, a release pull request, approval by the user, the release workflow. Use when preparing a release or changing versioning, tagging or image publishing."
license: Apache-2.0
---

# releases

- Before writing a release workflow, read the skill `setup-release-me` in the repository `release-me`.
- Versions follow SemVer and come from the Conventional Commits since the last tag.
- Releases are cut with `release-me`, run by its action pinned by commit hash. No other tool.
- `release-me.yaml` at the root holds only keys that differ from the defaults.
- `release-me` opens and updates a release pull request with version and changelog.
- The user merges the release pull request. That merge is the approval. The next workflow run tags and releases it.
- The workflow runs on `push` to the default branch and on `pull_request` with `labeled` and `unlabeled`. A label run handles only release pull requests of the repository itself.
- The job mints a GitHub App token and checks out with it, with `fetch-depth: 0` and `persist-credentials: false`. A label run checks out the base branch.
- The App token has `contents: write`, `pull-requests: write` and `issues: write`. The job keeps `contents: read`.
- A step that builds or publishes runs only when the action output `tags` is not empty.
- The tag builds one image per component, tagged with the full version without `v`.
- Every image is signed and has an SBOM attached.
- The default branch is releasable at any time. A fix is a new release.

## Never

- Merge, approve or enable auto-merge on a release pull request.
- Create or move a tag by hand.
- Publish a release or an image outside the release workflow, except a candidate (`release-candidate`).
- Edit the changelog by hand.
- Change a published release or image.

## Check

- The release pull request shows the version the commits since the last tag demand.
- `release-me check` passes with the token in the environment.
