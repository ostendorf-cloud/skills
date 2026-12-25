# AGENTS.md

The skills apply and are not repeated here.

Ask the user by the skill `ask-user`: through the question tool, not as text at the end of a message. A run without a person returns the question and does not guess.

A collection of convention skills for coding agents, with the documentation site and the landing page that present them.
What it is and what it leaves out: `CONCEPT.md`.

## Commands

- `task check`: every check, as CI runs them.
- `task catalog`: write the catalog pages and `apps/landing/content/catalog.json` from the skills.
- `task fmt`: format the Python code.

## Components

A feature here changes every component it touches:

- The skill in `skills/<group>/<name>/SKILL.md` and its entry in `.claude-plugin/plugin.json`.
- The generated catalog pages in `docs/03.catalog/` and `docs/de/03.catalog/`, and `apps/landing/content/catalog.json`. Run `task catalog`, never edit them.
- The documentation in `docs/` and `docs/de/`, English and German.
- The landing page in `apps/landing/`, when the skill count or the wording it shows changes.
- Tests in `tests/` for every script in `scripts/`.
- `CONCEPT.md`, when a change alters what the collection does, leaves out or rests on.
- The plugin `plugins/guardrails/`, its settings templates and its page `02.guides/5.guardrails.md` in `docs/` and `docs/de/`.
