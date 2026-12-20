---
name: multi-arch-images
description: "Rules for building a container image for several platforms in CI: native runner per platform, push by digest, one merge job. Use when building or publishing a container image for more than one platform in CI."
paths: ".github/workflows/**"
license: Apache-2.0
---

# multi-arch-images

Rules for the image file are in `container-images`. Rules for the release are in `releases`.

## Build

- Build `linux/amd64` and `linux/arm64`.
- Public repository: one job per image and platform, at the same time, on a native runner (`ubuntu-latest`, `ubuntu-24.04-arm`). Use a matrix with `fail-fast: false`. The matrix has the image and the architecture as axes. An `include` entry names the architecture and adds only the runner and the platform.
- Private repository: one job per image on the user's own runner, which builds all platforms with QEMU. The runner label is configuration.
- A platform job pushes by digest only, with SBOM and provenance. It hands its digest to the merge job as an artifact, one file per platform.
- One merge job per image runs `docker buildx imagetools create` from the digests, sets the version tag and signs the index digest.
- A version that is already in the registry is not built again. The merge job only signs it if it has no signature.
- Jobs that use the image wait for the merge job.
- Each step is a task. The workflow passes only the name and the platform.
- A local command builds all platforms with QEMU and pushes nothing.
- A stage whose output does not depend on the platform runs on `$BUILDPLATFORM`.

## Never

- A tag per platform.
- QEMU in the CI of a public repository.
- A merge by pull and re-push.
- An `include` entry for a platform without the key of the architecture: it overwrites the other platform.

## Check

- `docker buildx imagetools inspect` of the tag lists both platforms and their attestations.
- The run has one platform job per image and platform, and the arm64 job ran on an arm runner.
