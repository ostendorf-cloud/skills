---
name: landing-page
description: "Rules for the public landing page of a product: header, sections, run-time links and legal addresses, truthful content. Use when building or changing a landing page."
paths: "**/landing/**"
license: Apache-2.0
---

# landing-page

## Build

- Own app, prerendered to HTML. The shared UI library and the tokens of the product. No second UI library.
- Locale, light, dark and system: skills `i18n` and `theming`, controls included.
- Aim for a calm accent, tight headlines, eyebrow labels and a window around the product picture.
- Every statement is true according to the documentation.

## Header

- Product name on the left.
- Top right in this order: documentation link, language control, colour mode control, repository as an icon link.

## Sections, in order

1. Hero: headline, one sentence, two buttons, a real screenshot in a window frame, light and dark.
2. Features: icon cards in a grid.
3. How it works: numbered steps.
4. Self hosting and licence, with the security model in two honest sentences.
5. Closing call to action.
6. Footer with imprint and privacy links.

- The main button goes to the documentation, the second to the repository.
- A planned hosted service is a modest note, no date, price or form.

## Settings

- Links and legal addresses are run-time settings. Build values are the defaults.
- A legal link is absent when its address is empty.
- Canonical links, sitemap and `robots.txt` stay build-time.

## Never

- Invented numbers, customers, testimonials or prices.
- Tracking, an external font, a CDN, a request to another origin.
- A script or style injected at run time that needs `unsafe-inline`.
- A hand-drawn mock-up in place of a screenshot.
- Layout shift from images or late settings.

## Check

- Both locales, both modes, 1440px and 360px: render and look.
- The accessibility scan has no finding.
- The page loads without a policy violation.
- Links point where the settings say, with and without legal addresses.
