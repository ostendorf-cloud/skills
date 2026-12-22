---
name: concept
description: "What a CONCEPT.md holds: purpose, users, what the product does and does not do, its basics. Use when creating or changing CONCEPT.md, or when a change alters what the product does or leaves out."
paths: "CONCEPT.md"
license: Apache-2.0
---

# concept

`CONCEPT.md` at the root says what the product is now. The README tells a user how to start, a record in `decisions/` says why one costly choice was made.

- Sections, in this order, all required:
  1. Purpose: the problem it solves.
  2. Users: who it is for.
  3. What it does.
  4. What it does not do: what is left out on purpose, each with its reason.
  5. Basics: the three to seven ideas everything else rests on.
- Max 800 words, about two screens.
- Present tense, the state of the default branch.
- Change it in the pull request that changes what it says.
- Without a product, for example infrastructure or a package tap, describe the repository the same way.
- `AGENTS.md` points to it (skill `agents-md`).
- When it is missing, draft it from the code and the README, and ask the user to confirm Purpose and What it does not do.

## Public repository

- The file is public. Leave out thoughts on money, customers or law, addresses and names of other private projects.
- Such a part goes into the private repository it belongs to. Without one, it goes into a task.
- Do not write that something was left out.

## Never

- History, plans, a roadmap or a task list.
- Install steps, settings or commands. They belong in the README and the documentation.
- The reasons for a choice that has a record. Link the record.

## Check

- Every statement is true for the code of the same commit.
