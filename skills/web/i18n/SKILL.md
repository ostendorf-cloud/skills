---
name: i18n
description: "Rules for languages in a web app: locale in the path, message keys, formats, the language switch. Use when adding visible text, a page, a locale or a date or number format."
paths: "**/locales/**, **/i18n/**, **/*.vue"
license: Apache-2.0
---

# i18n

## Path

- Every page lives under a full locale tag: `/en-US/...`, `/de-DE/...`. The default locale has its prefix too.
- A locale is named by its full tag everywhere: paths, file names, config, plans and docs. A route in a plan reads `/<locale>/login` with `<locale>` being `en-US` or `de-DE`.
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
- The control shows the flag of the current locale, updated at once.
- The flag is decoration with `aria-hidden`. The language name labels the control.
- Flags are inline SVG.
- The stored locale shows in the first paint: no wrong flag after a reload.

## Never

- A sentence built from fragments.
- An emoji flag.
- A flag as the only name of a language.
- A short locale code such as `de` or `en`.

## Check

- A check finds missing, unknown, unused and undefined keys, empty texts and fixed text.
- It also finds placeholders or a number of plural forms that differ from `en-US`.
