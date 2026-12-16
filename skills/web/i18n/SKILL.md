---
name: i18n
description: "Rules for languages in a web app: locale in the path, message keys, formats, the language switch. Use when adding visible text, a page, a locale or a date or number format."
paths: "**/locales/**, **/i18n/**, **/*.vue"
license: Apache-2.0
---

# i18n

## Path

- Every page lives under a full locale tag: `/en-US/...`, `/de-DE/...`. The default locale has its prefix too.
- Nuxt: `@nuxtjs/i18n` with strategy `prefix`.
- First visit picks the locale in this order: path, stored choice, browser language, configured default.

## Text

- Every visible text is a message key. This includes `aria-label`, `title`, placeholders and error texts.
- One JSON file per locale. `en-US` is the source. Every locale has every key.
- Keys are named by place and purpose: `tasks.list.empty.title`.
- A whole sentence is one message with named placeholders.
- Plurals use the plural form of the library.
- An API error shows the message of its error code. Unknown code: a generic message.

## Formats

- Dates, times, numbers and relative times go through `Intl` with the active locale.

## Switch

- The switch keeps the user on the same page.
- A language is listed under its own name: Deutsch, English.

## Never

- A sentence built from fragments.
- Flags for languages.

## Check

- The check for missing keys, unused keys and fixed text passes.
