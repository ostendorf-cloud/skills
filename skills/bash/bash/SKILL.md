---
name: bash
description: "Rules for Bash and POSIX sh scripts: target systems, strict mode, arguments, ShellCheck, shfmt, bats. Use when writing or changing a shell script."
paths: "**/*.sh, **/*.bash, **/*.bats"
license: Apache-2.0
---

# bash

When Bash is right: skill `scripts`.

## Target systems first

- Find out where the script runs: existing shebangs, CI runners, base images, the README. Not clear: ask the user. Nobody to ask: state the assumption.
- Use a header comment only for a portability constraint the script cannot show.
- Then read `references/targets.md` and tell the user what these systems forbid. Forbid nothing for a system that is not needed.
- Bash everywhere: `#!/usr/bin/env bash`. One system without Bash: `#!/bin/sh`.

## Shape

- Order: shebang, optional header comment, `set`, constants, functions, `main "$@"` as the last line.
- Start with `set -euo pipefail`, in sh as `references/targets.md` says.
- `-e` is off inside `if`, `&&`, `||` and every function called there. Check those commands explicitly: `cmd || die "message"`.
- `die` prints to stderr and exits.
- Declare `local` and assign from a command on separate lines.
- Arguments: a `while`/`case` loop with long flags, `--help` and `--`. Unknown flag or missing value: exit 2.
- Quote every expansion. Argument lists are arrays. `[[ ]]`, not `[ ]`. In sh: `"$@"` and `[ ]`.
- Temporary files: `mktemp`, removed by `trap ... EXIT`.

## Tools

- `shellcheck` without findings. A `disable` names the code and the reason.
- `shfmt -i 2 -ci`.
- Tests with `bats-core`: exit code, stdout, stderr, one wrong usage. Stub other programs through `PATH`.

## Never

- `eval`, SUID, parsing `ls`, `curl | sh`.
- A command stored in a string.
- A feature that a target system lacks.

## Check

- `shellcheck`, `shfmt -d -i 2 -ci` and `bats` pass.
- The tests ran on every target system, or the answer says on which they did not.
