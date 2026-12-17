# Contributing

## Set up

```sh
mise install
git config core.hooksPath hooks/git
```

The commit hook needs `python3` on the path. To use it in another repository, point `core.hooksPath` of that repository at `hooks/git` of this one.

## Write a skill

Read `skills/meta/write-skill/SKILL.md` first. Add the skill to `.claude-plugin/plugin.json`. One skill per pull request.

## Checks

```sh
task check
```

| Check | Rule |
|---|---|
| `check:layout` | Every skill is `skills/<group>/<name>/SKILL.md`, listed in `plugin.json`, with a unique name |
| `check:size` | Body max 300 words, description max 240 characters |
| `check:neutral` | No skill names the owner of this repository |
| `check:gitignore` | The `.gitignore` matches the stacks of its managed region |
| `check:licences` | Licence file, `license` in every skill, SPDX line in every script |
| `check:lint` | `ruff` on the Python code |
| `check:test` | Unit tests of the hook and the checks |
| `check:commits` | Commit messages from `origin/main` to `HEAD` |

CI runs one job per check, named like the check.

## Commits and pull requests

The rules are the skills `commit` and `pull-request`: Conventional Commit, signed, signed off, squash merge.
