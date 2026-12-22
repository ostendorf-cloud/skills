---
name: scripts
description: "Choice between Bash and Python for a script, and where scripts and hooks live. Use when a task, hook or CI step needs more than a short command sequence, or before writing any script."
paths: "scripts/**, hooks/**, **/*.sh, **/*.bash, **/Taskfile.yaml"
license: Apache-2.0
---

# scripts

## Language

- The user names the language: use it. For Bash on request, the limits below do not apply.
- Bash: a wrapper around other programs, max 100 lines.
- Python: everything else. Always when one of these holds:
  - more than 100 lines
  - data structures beyond a simple array
  - JSON, YAML or other structured data parsed by hand
  - nested or non-linear control flow
  - a Python library makes it easier
- A Bash script that crosses a limit is rewritten in Python in the same change.
- Bash or sh: skill `bash`. Python: skill `python`. A Python tool that others install, or that needs a third-party package: skill `python-package`.
- In a Go repository a Go program under `cmd/` is also fine.

## Place

- A task or CI step may hold one command or a short sequence of commands.
- A condition, a loop or more than about ten lines: a script in `scripts/`.
- Tests in `tests/`.
- A git hook is a thin file that calls or imports the script.

## Every script

- Exit code: 0 fine, 1 finding or failure, 2 wrong usage.
- Results go to stdout, messages to stderr.
- A message about a file names file and line.

## Never

- A script without a test.
- A script that prints a secret or takes one as a flag value. Use an environment variable, a file or stdin.

## Check

- The lint and test checks of the repository pass and cover the script.
