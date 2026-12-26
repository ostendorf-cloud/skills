---
name: website
description: "Rules for a content site or a small product site: static or API, docs, footer, its own imprint and privacy page. Use when building or changing a site. Not one landing page (landing-page), not an app (web-app)."
paths: "apps/site/**"
license: Apache-2.0
---

# website

## Kinds

- A content site is `apps/site`. A small product site takes its landing from skill `landing-page`.
- Both are prerendered to HTML (skill `nuxt`), served by `static-server`, built as the image `build/site`.

## Static or API

- A site is static files only.
- Add an API only to store data, sign in a user, send a form or hold a secret.
- The API is a Go service (skill `go`) with its own image.
- Contact without an API is a `mailto:` link.

## Generated files

- A generated file, such as a contact card, is committed.
- `task generate` runs its generator (skill `tasks`).
- A check regenerates it and fails on a difference (skill `checks`).
- The Node build stage has no Python.

## Docs

- On `docs.<domain>`, as their own duxt app and image (skills `duxt`, `cloudflare`).
- Linked from the header.

## Header

- Controls follow skills `i18n` and `theming`.

## Footer

- Legal links: run-time settings `imprint_url` and `privacy_url`. Empty: no link.
- A copyright line and the repository link.

## Imprint and privacy

- Every site has its own, in all its languages. Its docs link to them.
- Text: approved blocks of the shared UI library, only those true for the site.
- Blocks written for another operator: link to the user's pages instead.
- Data only this site handles: describe it, quoted in the pull request.
- Operator data: run-time settings. Missing: no legal text.

## SEO

- Skill `seo`.

## Statistics

- Skill `statistics`.
- Cookies and consent: skill `cookie-consent`.

## Never

- Other legal text without asking the user.
- Operator data in repository, image or defaults.

## Check

- Render both locales and both modes.
- Legal links and pages, with and without settings.
