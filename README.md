# skills

Convention skills for coding agents, packaged as one Claude Code plugin. Each skill is short on purpose: it loads into the context of a model.

## Install

```sh
claude --plugin-dir /path/to/skills
```

## Layout

One skill per topic under `skills/<group>/<name>/SKILL.md`. A skill that belongs to file types names them in `paths` and loads only there.

## Commit hook

```sh
git config core.hooksPath /path/to/skills/hooks/git
```

The hook refuses a commit message that breaks the rules of the skill `commit`.

## Checks

```sh
mise install
task check
```

| Check | Rule |
|---|---|
| `check:layout` | Every skill is `skills/<group>/<name>/SKILL.md` and listed in `plugin.json` |
| `check:size` | Body max 300 words, description max 240 characters |
| `check:neutral` | No skill names the owner of this repository |
| `check:licences` | Licence file, `license` in every skill, SPDX line in every script |
| `check:lint` | `ruff` on the Python code |
| `check:test` | Unit tests of the hook and the checks |

CI runs one job per check.

## Licence

Apache-2.0.
