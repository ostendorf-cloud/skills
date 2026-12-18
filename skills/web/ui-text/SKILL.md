---
name: ui-text
description: "Rules for the words in an interface: descriptions of settings, help texts, empty states, hints, errors, buttons. Use when writing or changing any text a user reads in an app, in every language."
paths: "**/locales/**, **/i18n/**"
license: Apache-2.0
---

# ui-text

## A description of a setting

- Says what the reader chooses and what then happens: "Choose the project in which an agent creates a task when it has a suggestion for a prompt."
- Starts with a verb, from the side of the reader.
- Uses the nouns of the product: task, project, runner. Never a general word in their place.
- Names what happens when the field stays empty, as its own short sentence.
- Gives one example where the idea is new.
- Would be wrong under any other setting. A sentence that fits everywhere says nothing.

## Other texts

- An empty state says what belongs here and offers the button that creates the first one.
- A button names its action with verb and object: "Create project".
- An error says what went wrong and what to do next. No code alone, no blame.
- A confirmation names the thing and the consequence: "Delete the runner build-1? Its runs stop."
- A hint appears where the question arises, not on another page.

## Language

- Short sentences, active voice, one idea per sentence.
- American spelling.
- No chains of abstract nouns. No filler, no praise.
- The same thing has the same name everywhere.
- Every language is written in that language, not translated word by word.
- German addresses the reader as "du".

## Never

- A text that sends the reader to the API or a file for something the app can do.
- A description that repeats the label.
- A sentence a reader cannot act on.

## Check

- Read every changed text aloud, alone, without its label. It still says what to do.
- Every list that can be empty has an empty state with its button.
