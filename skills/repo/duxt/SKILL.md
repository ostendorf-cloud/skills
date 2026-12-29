---
name: duxt
description: "Mechanics of documentation built with duxt: folders, front matter, ordering, languages, the API reference, checks. Use when changing the docs folder or the docs app."
paths: "docs/**,apps/docs/**,build/docs/**"
license: Apache-2.0
---

# duxt

## Layout

- Keep only Markdown content and navigation in `docs/`.
- Extend duxt in `apps/docs`. Never fork it.
- Static build, image: `references/static-build.md`.
- Language switch, drawer style: `references/client-workarounds.md`.
- Preview pictures: set `ogImage.security.renderTimeout` to `120_000` in `apps/docs/nuxt.config.ts`.
- Number folders: `01.getting-started`, `02.guides`.
- With a separate landing page, override `app/pages/index.vue` to redirect (301) to the first page in the route language.
- Number files `1.name.md` for sidebar order. URLs omit numbers.
- Every folder has `.navigation.yml` with `title` and `icon`.
- Links are absolute paths without number or extension: `/guides/name`.
- Reuse text with `_partials/`.

## Front matter

- Every page has `title`, `description` and `icon` (`lucide:name`).
- No `#` heading in the body: the title is the heading.
- A moved page lists its old paths in `redirectFrom`. Below a path: `references/static-build.md`.
- A draft is named `name.draft.md`.

## Languages

- English is in `docs/`. German is in `docs/de/` with the same names and numbers.
- Set languages in `app.config.ts`: `duxt.locales` and the source's `locales`.
- `i18n.defaultLocale` and `duxt.sourceOptions.defaultLocale` are `en-US`, the language of `docs/`, whichever language `/` leads to.
- A German folder file carries the German title.

## API reference

- A generated section of type `openapi` reads the contract file. Add the duxt API reference layer to `extends`.
- Never copy or edit the contract for the docs.

## Brand

- Set the title, the logo and the tokens in `app.config.ts` and a stylesheet. No font or script from another origin.

## Statistics

- Skill `statistics`.

## Never

- A CDN, an external font.
- `unsafe-inline` in the policy of the served site.

## Check

- `duxt report` has no error and no warning, run after a build. A report with zero pages fails.
- The static export builds.
