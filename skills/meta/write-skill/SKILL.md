---
name: write-skill
description: "Rules for writing or changing a skill: neutral, terse, one rule per line, within a word limit. Use before creating or editing any SKILL.md."
license: Apache-2.0
---

# write-skill

Write the least that changes behavior.

## Content

- Only rules the model would break without the skill.
- One rule per line. Imperative. No prose paragraphs. A skill that is one procedure may use short paragraphs.
- No reasons, unless the reason decides an edge case.
- Use one short example only when needed for clarity.
- No history, no credits in the body, no praise, no summary.
- A rule lives in one skill. Refer to another skill by name, never repeat it.
- Tool names of agent programs: in references/, for every program.
- Exact values over adjectives: `max 72 characters`, not "short".
- American English spelling: color, organize, license, center.

## Neutral

- No name of a person, organization, domain or host.
- You may name a product, tool or its repository. Name owners only in required tool identifiers.
- A product may be the only example.
- Say "the user", not a name or "the owner".
- Examples use `example.com` and invented names.
- Keep user-specific values in configuration.

## Limits

- Body: max 300 words, split at whitespace, Markdown included.
- Description: max 240 characters. What it does, then when to use it.
- `name` equals the directory name.
- `license` in the frontmatter.
- Scope with `paths` when the skill belongs to file types.
- A long list or table: `references/<topic>.md`, named where it is needed.
- A reference: max 800 words. Split by the case that needs it.

## Layout

- In this collection, use `skills/<group>/<name>/SKILL.md`. List `./skills/<group>/<name>` in the `skills` array of `.claude-plugin/plugin.json`.
- For product usage, use `skills/<name>/SKILL.md` in the product repository. Keep `.claude-plugin/plugin.json` without the `skills` field.
- File order: what to do, then `Never`, then `Check`.

## Check

- `task check` passes.
