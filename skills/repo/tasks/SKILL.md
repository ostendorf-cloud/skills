---
name: tasks
description: "The standard tasks every repository offers through its Taskfile: dev, up, build, image, check, fmt, generate. Use when creating or changing a Taskfile or when a step needs a command."
paths: "**/Taskfile.yaml"
license: Apache-2.0
---

# tasks

- The task runner is `task` with one `Taskfile.yaml` at the root. Every repeated step of the repository is a task.
- Standard names, each present when the repository has the thing:
  - `dev`, `up`, `down`, `reset`: the local environment, skill `local-dev`.
  - `build`: builds every component. `build:<component>` builds one.
  - `image`: builds every container image through the Compose build. `image:<name>` builds one.
  - `check`, `check:<name>`: skill `checks`.
  - `fmt`: formats everything.
  - `generate`: runs every generator.
  - `clean`: removes build output.
- Every task has a `desc`.
- `task` without a name lists the tasks.
- A task takes its input as a variable with a default.
- A task that needs another one names it in `deps`. An ordered sequence calls `task:` inside `cmds`.
- `task` runs `sh:` variables with the same command text once and shares the output. A temporary directory therefore has its own text per task: `mktemp -d -t <task>.XXXXXX`.
- Documentation and CI name the task, never the command behind it.

## Never

- A command in the README or in CI that a task could hold.
- Two tasks for the same step.
- A task that asks a question on the terminal.
- A second task runner, a Makefile or scripts in `package.json` as the entry point.

## Check

- `task --list-all` shows no task without a description.
