---
name: writing
description: "Rules for every text a person reads: docs, README, landing page, interface text, errors, commit and pull request text. Use before writing or changing prose, so it states checkable facts and does not read generated."
paths: "**/*.md, **/locales/**, **/i18n/**"
license: Apache-2.0
metadata:
  credits: "Patterns drawn from Wikipedia: Signs of AI writing (CC BY-SA 4.0), stop-slop by Hardik Pandya (MIT), no-ai-slop by Peter Yang (MIT), the Google developer documentation style guide and the Microsoft Writing Style Guide."
---

# writing

## Say something

- Every sentence states a fact the reader can check against the docs or the behavior.
- A sentence that fits another product goes.
- Give the mechanism with its values: "A feat bumps the minor version", not "The entry types decide the version".
- Name the command, file or setting.
- A number replaces an unmeasurable adjective: small, simple, fast.
- A label names its thing: `app.yaml`, not "A small app.yaml and the commands that check it".

## Sentences

- Full sentences, one idea each. Only headings, labels, buttons and commit subjects are phrases.
- Active voice, present tense, "you" for the reader.
- "is" and "has", not "serves as" or "offers".
- Verbs, not chains of abstract nouns.
- Condition first, then the instruction.
- One term per thing. Repeat it.
- No third list item for rhythm, no second noun for balance.
- A contrast only against what a reader would assume.
- An effect gets its own sentence, no "-ing" tail.

## Shape

- The point comes first. No opener that announces, no closing sentence that sums up or judges.
- A heading names the content, in sentence case, without end punctuation.
- No list of bold labels.
- American English. No semicolon, dash as punctuation or exclamation mark.
- No emoji, except where skill `readme` puts one.
- German addresses "du". "Sie" only in texts the owner chose, listed in `FORMAL_KEYS`. Write each language natively.

## Never

- The patterns of `references/patterns.md`. Read it before writing more than a paragraph. `references/checked-patterns.md` (German: `references/checked-patterns-german.md`): only for a finding of `task check:wording`.
- A number, quote or source nobody can look up.
- Prose checklists (`references/checks-for-the-reader.md`).

## Check

- `task check:wording` passes. `wording-ok: <reason>` exempts the line of a quotation.
