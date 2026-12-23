---
name: write-skill
description: "Rules for writing or changing a skill: neutral, terse, one rule per line, within a word limit. Use before creating or editing any SKILL.md."
license: Apache-2.0
---

# write-skill

A skill costs context every time it loads. Write the least that changes behavior.

## Content

- Only rules the model would break without the skill.
- One rule per line. Imperative. No prose paragraphs. A skill that is one procedure may use short paragraphs.
- No reasons, unless the reason decides an edge case.
- No examples, unless the rule is unclear without one. Then one, short.
- No history, no credits in the body, no praise, no summary.
- A rule lives in one skill. Refer to another skill by name, never repeat it.
- Tool names of agent programs: in references/, for every program.
- Exact values over adjectives: `max 72 characters`, not "short".
- American English spelling: color, organize, license, center.

## Neutral

- No name of a person, organization, domain or host.
- A product, tool or its repository may be named by its own name. Never its owner.
- A product may be the only example when it is a good one.
- Say "the user", not a name or "the owner".
- Examples use `example.com` and invented names.
- A value that differs per user is described as configuration, not written in.

## Limits

- Body: max 300 words, split at whitespace, Markdown included.
- Description: max 240 characters. What it does, then when to use it.
- `name` equals the directory name.
- `license` in the frontmatter.
- Scope with `paths` when the skill belongs to file types.
- A long list or table: `references/<topic>.md` next to `SKILL.md`, named in the body.

## Layout

- `skills/<group>/<name>/SKILL.md`, listed in `.claude-plugin/plugin.json`.
- Order in the file: what to do, then `Never`, then `Check`.

## Check

- `task check` passes: layout, size, neutral, licenses.
- Delete every line the model does not need.
