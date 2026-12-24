---
name: binary-releases
description: "How a Go command line tool is released as archives: platforms, signed checksums, draft release, provenance, optional Homebrew formula. Use when adding or changing the release of a program people download."
license: Apache-2.0
---

# binary-releases

Version, release pull request and approval: skill `releases`. This skill adds the files of the release.

## Build

- `goreleaser` builds, archives and signs. It never touches the GitHub release. Settings: `references/goreleaser.md`.
- Platforms: darwin, linux and windows, each on amd64 and arm64. `CGO_ENABLED=0`.
- The checks `goreleaser` and `release-build`: skill `checks`.

## Sign

- Keyless `cosign` signs the checksums file, which covers every archive.
- The repository is public: the signature writes its name to a public log for good.
- Provenance is attested for the archives and the checksums file. A failed attestation does not block the release.

## Publish

- `release-me.yaml` sets `github-release-draft-until-assets-attach: true`.
- The jobs `release`, `assets` and `publish` run in one workflow: `references/workflow.md`.
- The release stays a draft until every archive, the checksums file and its signature are attached.
- After a failure, "Re-run failed jobs" of the run finishes the draft.
- The README says how to install and verify a download: `references/verify.md`.
- Homebrew formula, only when the user wants one: `references/homebrew.md`.

## Never

- A public release without the signature of its checksums file.
- A second workflow triggered by the release: a draft fires no event.
- A keyless signature in a private repository.

## Check

- `task check` passes.
- The commands of the README verify an archive of the newest release.
