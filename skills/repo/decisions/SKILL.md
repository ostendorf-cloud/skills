---
name: decisions
description: "Where a decision lives and how a decision record is written and read. Use when making a choice that binds later changes, writing or superseding a record, or before changing code a record may bind."
paths: "decisions/**"
license: Apache-2.0
---

# decisions

| Binds | Place |
|---|---|
| every repository of any user | a skill in the skills repository |
| every project of the installation | installation decisions document of the task tool |
| several repositories of one project | project decisions document of the task tool |
| one repository | `decisions/` in that repository |

- Write a record when a choice between real options binds later changes, no skill settles it, and it is costly to undo.
- File name `decisions/NNNN-<slug>.md`: four digits, the next free number.
- Front matter: `status` (`proposed`, `accepted` or `superseded`), `superseded_by` (when superseded), `date`.
- Sections: Context, Options, Decision, Consequences. At most one screen.
- A new record supersedes an accepted one. The old record gets `status: superseded` and `superseded_by`, its only allowed edit.
- Before a change, list `decisions/` and read every accepted record whose title touches the area.
- Decisions from the documents of the task tool arrive in the brief and bind the same way.
- When a skill and a record conflict, the record wins in its repository. The pull request names the conflict.
- The sample record is in `references/record.md`.

## Never

- Write a record for what a skill or a linter config already rules.
- Renumber or delete a record.
- Edit the content of an accepted record.
- Put a cross-repository decision in `decisions/`.

## Check

- File names match `NNNN-<slug>.md`.
- Every record has the front matter and the four sections.
- Every `superseded` record names `superseded_by`, and that record exists.
