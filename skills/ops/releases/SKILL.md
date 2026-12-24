---
name: releases
description: "How a release is cut with release-me: version from the commits, a release pull request, approval by the user, the release workflow. Use when preparing a release or changing versioning, tagging or image publishing."
license: Apache-2.0
---

# releases

- Before writing a release workflow, read `references/workflow.md` and the skill `setup-release-me` in the repository `release-me`.
- Versions follow SemVer and come from the Conventional Commits since the last tag.
- Releases are cut with `release-me`, run by its action pinned by commit hash. No other tool.
- `release-me.yaml` at the root holds only keys that differ from the defaults.
- Below 1.0.0 it sets `bump-minor-pre-major: true`, so a break raises the minor version. The user decides on 1.0.0, set by a `Release-As: 1.0.0` footer.
- A deprecation gets its own changelog entry: `references/changelog.md`.
- A release with a break has a fenced block `release-me-notes` in the release pull request, with the steps from every `BREAKING CHANGE:` footer.
- `release-me` opens and updates a release pull request with version and changelog.
- The user merges the release pull request. That merge is the approval. The next workflow run tags and releases it.
- The tag builds one image per component, tagged with the full version without `v`. A command line tool that people download: skill `binary-releases`.
- Every image is signed and has an SBOM attached.
- The module of a Go library needs only its tag: no build job, image or upload for it.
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
