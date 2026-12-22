---
name: agents-md
description: "What an AGENTS.md holds and what stays out, and that CLAUDE.md only points to it. Use when creating or changing an AGENTS.md or a CLAUDE.md."
paths: "**/AGENTS.md, **/CLAUDE.md"
license: Apache-2.0
---

# agents-md

- `CLAUDE.md` is the one line `@AGENTS.md`, nothing else.
- First line after the title of `AGENTS.md`: "The skills apply and are not repeated here."
- Second line, a paragraph of its own: "Ask the user by the skill `ask-user`: through the question tool, not as text at the end of a message. A run without a person returns the question and does not guess."
- These two lines are the only text that repeats a skill.
- Sections of `AGENTS.md`, in this order. Leave out one with nothing to say.
  1. What the project is, in one sentence, and a pointer to `CONCEPT.md` (skill `concept`).
  2. Layout, only where it surprises.
  3. Commands.
  4. Components: what a feature in this repository changes (rule in skill `pull-request`).
  5. Constraints an agent cannot see from the code.
  6. Deviations from the skills, each with its reason.
- Out: anything a skill, a check, `CONTRIBUTING.md`, `CONCEPT.md` or the README already says.
- Max 400 words per file. More detail goes into a nested `AGENTS.md` of the directory it concerns, which the root file names, or into a skill.
- Change it in the same pull request as the thing it describes.
- Every repository has the check `agents-md`: `scripts/check_agents_md.py`, the same file in every repository.

## Never

- Any other rule that holds for every repository. It belongs in a skill.
- History.
- A copy of a skill.

## Check

- `task check:agents-md` passes.
