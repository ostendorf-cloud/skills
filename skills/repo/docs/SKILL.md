---
name: docs
description: "Rules for user documentation and the README: what they hold, when they change, wording. Use when writing or changing documentation, a README or any feature a user can see."
paths: "docs/**,README.md"
license: Apache-2.0
---

# docs

## Content

- User documentation lives in `docs/`, built as a site (skill `duxt`).
- Sections: Getting started, Guides, Concepts, Reference, Operations.
- A guide is one task, named by the task.
- Concepts explain how it works. Reference lists settings, errors, commands and the API.
- Every setting has name, type, default and an example.
- Every command and example was run.

## README

- What it is, status, a quick start of at most ten lines, a link to the documentation.
- Installation details, configuration tables, guides and reference live in the documentation.

## Languages

- Every page exists in English and in German. English is the source.
- German is natural, addresses the reader as "du" and keeps product and code terms.

## When

- A pull request that changes what a user sees or sets changes the documentation in both languages.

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

- The site builds statically without a broken link.
- Both languages have the same pages.
