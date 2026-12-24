---
name: website
description: "Rules for a content site or a small product site: static or API, docs, footer with central legal links. Use when building or changing a site. Not one landing page (landing-page), not an app (web-app)."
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
- The language control shows the flag of the current language.

## Footer

- Links to imprint and privacy on the central legal site, as the run-time settings `imprint_url` and `privacy_url`.
- A copyright line and the repository link.

## SEO

- Head, sitemaps, `robots.txt`, root page and the check of the built files: skill `seo`.

## Statistics

- Skill `statistics`.
- Cookies and consent: skill `cookie-consent`.

## Never

- Legal text in the site.
- The name of the central legal site. It is a setting.

## Check

- Render both locales and both modes.
- Legal links follow the settings, with and without addresses.
