---
name: docs
description: "Rules for user documentation: structure, languages, wording, when it changes. Use when writing or changing documentation or any feature a user can see."
paths: "docs/**"
license: Apache-2.0
---

# docs

## Place and build

- Markdown in `docs/`, built as a site by a Nuxt documentation layer (example: duxt).
- The site uses the shared UI library and the tokens of the product.

## Structure

- Getting started: install and first result.
- Guides: one task per page, named by the task.
- Reference: configuration, API from the OpenAPI file, CLI.
- Operations: run, back up, upgrade.

## Languages

- Every page exists in English and in German. English is the source.

## When

- A pull request that changes what a user sees or sets changes the documentation in both languages.
- Every setting is documented with name, type, default and an example.
- Every command and example was run.

## Wording

- Short full sentences. Active voice. Present tense.
- One term per thing, the same one as in the interface.
- A step starts with a verb. One action per step.
- Address the reader as "you".

## Never

- Documentation of a feature that does not exist yet.
- A screenshot where text does it.
- "simply", "just", "easy", hype words, exclamation marks.
- A second page that explains the same thing. Link instead.
- A real host, name, token or address in an example. Use `example.com`.

## Check

- The site builds without a broken link.
- Both languages have the same pages.
