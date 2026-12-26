---
name: landing-page
description: "Rules for the public landing page of a product: own mark and accent, header, sections, install switch, run-time links and legal addresses, truthful content. Use when building or changing a landing page."
paths: "**/landing/**"
license: Apache-2.0
---

# landing-page

## Build

- Own app, prerendered to HTML, on the shared UI library only.
- Locale and color mode: skills `i18n` and `theming`, controls included.
- Own mark and accent color per product. New look: skill `web-design` first.
- A background with depth (grid, glow or pattern) in CSS or SVG, contrast checked, `prefers-reduced-motion` respected.
- Tight headlines and eyebrow labels.
- Text: skill `writing`. German: read its `references/german.md` first.

## Header

- Left: product name.
- Right, in order: documentation link, language control, color mode control, repository link as the mark of its forge.

## Sections, in order

1. Hero: headline, one sentence, install or run switch, two buttons (documentation, then repository), a real screenshot in a window frame.
2. Features: icon cards.
3. How it works: numbered steps.
4. Comparison: a link only, to a docs table with sources and a checked-on date.
5. Self hosting, license and the security model in two sentences.
6. Closing call to action.
7. Footer with the legal links.

- A switch lists only ways that exist. An example with variants gets a switch too.
- A planned hosted service: a note without date, price or form.
- A product without a user interface: `references/no-interface.md`.

## Settings

- Links and legal addresses are run-time settings. An empty legal address shows no link.
- Canonical links, sitemap and `robots.txt`: skill `seo`.
- Statistics: skill `statistics`.

## Never

- Invented numbers, customers, testimonials or prices.
- A request to another origin.
- A script or style that needs `unsafe-inline`.
- A hand-drawn mock-up.
- Layout shift from images or late settings.

## Check

- Render both locales and modes at 1440px and 360px, and look.
- No accessibility finding, no policy violation.
- Links follow the settings, with and without legal addresses.
