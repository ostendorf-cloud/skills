---
name: releases
description: "How a release is cut: version from the commits, a release pull request, approval by the user. Use when preparing a release or changing versioning, tagging or image publishing."
license: Apache-2.0
---

# releases

- Versions follow SemVer and come from the Conventional Commits since the last tag.
- Releases are cut with the tool `release-me`, pinned in `mise.toml`. No other release tool.
- `release-me` opens and updates one release pull request with version and changelog.
- The user merges the release pull request. That merge is the approval.
- The merge creates the tag and the release.
- The tag builds one image per component.
- An image is tagged with the full version without `v`.
- Every image is signed and has an SBOM attached.
- The default branch is releasable at any time.
- A fix for a released version is a new release.

## Never

- Merge, approve or enable auto-merge on a release pull request.
- Create or move a tag by hand.
- Publish a release or an image outside the release workflow.
- Edit the changelog by hand.
- Change a published release or image.

## Check

- The release pull request shows the version the commits since the last tag demand.
