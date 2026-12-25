---
name: docs
description: "Rules for user documentation: what it holds, when it changes, wording. Use when writing or changing documentation or any feature a user can see."
paths: "docs/**"
license: Apache-2.0
---

# docs

## Content

- User documentation lives in `docs/`, built as a site (skill `duxt`).
- Sections: Getting started, Guides, Concepts, Reference, Operations.
- Reference lists settings, errors, commands and the API.
- Every setting has name, type, default and an example.
- Every flag of a command has name, short form if any, type, default and an example, in a table on the Reference page of the command.
- A hand-kept list of routes, codes, flags or limits has a test that compares it with its source.
- Every command and example was run.
- README: skill `readme`.

## Guide

- One task, named by the task.
- Form, in this order: one sentence on what runs at the end, what you need, numbered steps, how you see it worked, what comes next.
- A step starts with a verb and has one command.

## Concept page

- First a concrete case with real values, then the rule behind it, then the limits.
- A diagram only when a flow has more than three participants.

## Languages

- Every page exists in English and in German. English is the source of the facts, not of the sentences.
- German: read `references/german.md` of skill `writing` first.

## When

- A pull request that changes what a user sees or sets changes the documentation in both languages.

## Wording

- Text follows skill `writing`.
- A thing has the name it has in the interface.

## Never

- Documentation of a feature that does not exist yet.
- A screenshot where text does it.
- A second page that explains the same thing. Link instead.
- A real host, name, token or address in an example. Use `example.com`.

## Check

- The site builds statically without a broken link.
