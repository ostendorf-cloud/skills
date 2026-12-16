---
name: scripts
description: "Scripts and hooks are Python, not shell. Use when a task, hook or CI step needs more than a short command sequence."
paths: "scripts/**, hooks/**, **/*.sh, **/Taskfile.yaml"
license: Apache-2.0
---

# scripts

- A task may hold one command or a short sequence of commands.
- A condition, a loop or more than about ten lines: write a Python script in `scripts/`.
- In a Go repository a Go program under `cmd/` is also fine.
- Standard library only.
- Type hints on every function.
- `main(argv) -> int` returns the exit code: 0 fine, 1 finding, 2 wrong usage.
- Pure functions do the work. `main` only reads arguments and prints.
- Messages name file and line.
- Tests with `unittest` in `tests/`.
- Lint and format with `ruff`.
- Call other programs with an argument list.
- A git hook is a thin Python file that imports the script.

## Never

- A shell script in the repository.
- `shell=True`. A command built by string concatenation.
- A third-party package for a script.
- A script without a test.
- A script that prints a secret.

## Check

- `task check:lint` and `task check:test` pass.
