# Contributing

## Set up

```sh
mise install
git config core.hooksPath hooks/git
```

The commit hook needs `python3` on the path. To use it in another repository, point `core.hooksPath` of that repository at `hooks/git` of this one.

## Write a skill

Read `skills/meta/write-skill/SKILL.md` first. Add the skill to `.claude-plugin/plugin.json`. One skill per pull request. Run `task catalog` and commit the pages it writes.

## Guardrails

The plugin `plugins/guardrails/` and `scripts/guardrails.py` have their tests in `tests/test_guardrails*.py`. Each rule of a hook has a call that is blocked and a similar one that passes. The hooks and the script run with the `python3` of a user, so they keep to Python 3.9. Each program has its own hook file and input, and `tests/test_guardrails_live.py` runs the hooks and the settings of the script in Codex and Antigravity where they are installed. `plugins/guardrails/hooks/commit_msg.py` is a copy of `scripts/commit_msg.py`: change both.

## Checks

```sh
task check
```

`task --list-all` names every check. CI runs one job per check, named like the check. The documentation lists what each one enforces: `docs/02.guides/2.contribute.md`.

## Commits and pull requests

The rules are the skills `commit` and `pull-request`: Conventional Commit, signed, signed off, squash merge. The checks `commit-subjects`, `commit-signoff` and `commit-signatures` enforce the first three.
