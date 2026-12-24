---
name: tooling
description: "Tools and runtimes come from mise, pinned exactly. Use when a tool or runtime is needed, added, updated or called in a task, script or CI job."
license: Apache-2.0
---

# tooling

- `mise.toml` at the repository root names every runtime and every tool with its exact version.
- One version per runtime: at least the highest minimum any package or tool of the repository asks for.
- A tool that cannot run on that version: update the tool. No release of it can: ask the user.
- This covers languages, package managers, linters, generators, the task runner and CLIs used in checks.
- A missing tool is added to `mise.toml`, then installed with `mise install`.
- CI installs from the same `mise.toml`.
- Libraries of the project stay in the manifest of the language, with a committed lockfile.
- A container build uses the same versions as `mise.toml`.

## Never

- `go install`, `npx`, `pnpm dlx`, `pipx`, `brew`, `curl | sh` for a tool.
- A version range, `latest` or `lts`.
- A tool version in a second place that can drift.
- A task or script that assumes a tool is on the machine. Exception: git, the container engine, and Helm plugins, which a task installs at a pinned version.

## Check

- On a clean machine `mise install` and then `task check` succeed.
