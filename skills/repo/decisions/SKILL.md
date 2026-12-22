---
name: decisions
description: "When a choice deserves a decision record, where it lives, and how it is written, superseded and thinned out. Use when making a choice that binds later changes, writing a record, or before changing code a record may bind."
paths: "decisions/**"
license: Apache-2.0
---

# decisions

An answered question is not a record. Most pull requests write none.

## Before writing a record

Stop at the first yes.

1. Is it a convention that other repositories follow too? Make it a rule in a skill. Example: scripts are Python.
2. Do the code, a linter config or `CONCEPT.md` settle it? Write nothing. Example: a table name, the line length, "no user accounts".
3. Is it cheap to undo, without a real alternative, or nothing a later reader would question? Write nothing. Example: the library that parses dates.
4. Everything else is a record. Example: sessions in PostgreSQL, not Redis.

A second record in one pull request is a sign of too many. Check each again and say in the description why both stay.

## Place

| Binds | Place |
|---|---|
| one repository | its `decisions/` |
| several repositories | `decisions/` in the repository `decisions` of the organization |

- In a public repository, leave out what skill `concept` keeps private.

## Record

- File `decisions/NNNN-<slug>.md`: four digits, the next free number.
- Front matter, sections and samples: `references/record.md`. At most one screen.
- A new record supersedes an old one, which changes only its front matter.
- Too many records: `references/review.md`.

## Reading

- Before a change, list `decisions/` and read every accepted record whose title touches the area.
- A decision in the brief of a task binds the same way.
- When a skill disagrees with a record or `CONCEPT.md`, the project wins. Name the conflict in the pull request.

## Never

- Renumber or delete a record.
- Edit the content of an accepted record outside a review.

## Check

- Every record matches `references/record.md`.
- Every `superseded_by` names an existing record. Every `retired` record has `retired_to`.
