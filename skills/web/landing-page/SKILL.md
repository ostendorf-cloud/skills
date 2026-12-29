---
name: landing-page
description: "Rules for the public landing page of a product: own mark and accent, header, sections, install switch, run-time links and legal addresses, truthful content. Use when building or changing a landing page."
paths: "**/landing/**"
license: Apache-2.0
---

# landing-page

## Build

- Separate prerendered HTML app, shared UI library only.
- Locale and color mode: skills `i18n` and `theming`, controls included.
- Own mark and accent color per product, the same in docs and app. New look: skill `web-design` first.
- A background with depth (grid, glow or pattern) in CSS or SVG, contrast checked, `prefers-reduced-motion` respected.
- No own palette, only tokens for this decoration: skill `theming`.
- Public sites: `web-design`, `references/public-sites.md`.
- Text: skill `writing`. German: read its `references/german.md` first.

## Header

- Use the shared header’s documentation property. No custom header or manually placed documentation link.
- Left: product name immediately followed by documentation, even on phones.
- Right, in order: language, theme, repository (forge mark), app button if present.

## Sections, in order

1. Hero: headline, one sentence, install or run switch, two buttons (documentation, then repository), a real screenshot in a window frame.
2. Features: show what the product does.
3. How it works: numbered steps.
4. Comparison: only a link to a docs table with sources and checked-on date.
5. Self hosting, license, security model in two sentences.
6. Closing call to action.
7. Footer with legal links.

- Offer only available options. Give example variants a switch.
- Planned hosted service: note without date, price or form.
- No user interface: `references/no-interface.md`.

## Settings

- Configure links at runtime. Hide empty legal links.
- SEO: skill `seo`.
- Statistics: skill `statistics`.

## Never

- Invented numbers, customers or prices.
- Cross-origin requests.
- Scripts or styles requiring `unsafe-inline`.
- Hand-drawn mock-ups.
- Layout shift from images or late settings.

## Check

- Look at both locales and modes, rendered at 1440px and 360px.
- No accessibility finding, no policy violation.
- Links follow the settings, with and without legal addresses.
