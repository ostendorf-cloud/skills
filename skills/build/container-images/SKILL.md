---
name: container-images
description: "Rules for container images: Containerfile, multi-stage, FROM scratch, pinned bases, no root. Use when writing or changing a Containerfile or an image build."
paths: "**/Containerfile, **/Dockerfile*, **/.dockerignore, **/.containerignore, build/**"
license: Apache-2.0
---

# container-images

## Files

- The file is named `Containerfile`.
- The ignore file is `.dockerignore` at the context root. It is an allow list: `*`, then `!<path>` per build input, then `**/.env*` last.
- A registry token reaches a build as a secret mount.
- One image per component: `build/<image>/Containerfile`. One process per image.
- API and every frontend are separate images: `build/api`, `build/app`, `build/site`, `build/landing`, `build/docs`.

## Build

- Multi-stage. The build stage holds the tools, the runtime stage only the result.
- Copy dependency manifests and download before copying the source.
- Prerendered site: `references/static-site.md`.

## Runtime stage

- `FROM scratch` when the program is static. Go: `CGO_ENABLED=0`, copy CA certificates and time zone data in.
- The program needs other programs at runtime: the smallest base that has them, with the reason in a comment.
- Static frontend: `FROM` the `static-server` base image, pinned by version and digest. Copy the built files and `static-server.yaml`, run `/static-server check` in the build. The manifest sets `mode: spa` for an app, the `immutable` cache prefixes and `runtime_config` for runtime settings. No own file server.
- `USER 65532:65532`. Port above 1024.
- Runs with a read-only root file system. Writable paths are declared volumes.
- `ENTRYPOINT` in exec form.
- OCI labels: source, version, revision, licenses.

## Versions

- Every base image has its full version and digest: `golang:1.2.3-alpine3.20@sha256:...`.

## Never

- `Dockerfile`, `.containerignore`.
- A secret in the image, in `ARG` or in `ENV`.
- A shell, a package manager or build tools in the runtime stage without need.
- `curl | sh` in a build.

## Check

- The image builds, starts as user 65532 with a read-only file system and answers its health endpoint.
- Podman needs `--read-only-tmpfs=false` for this, else `/tmp` is writable.
