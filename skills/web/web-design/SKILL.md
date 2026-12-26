---
name: web-design
description: "How a user interface gets its look: ask the user first, then fixed visual rules against generated looking UI. Use before designing or restyling any screen, component or site."
paths: "**/components/**/*.vue, **/*.css, **/pages/**/*.vue, **/layouts/**/*.vue"
license: Apache-2.0
metadata:
  credits: "Visual rules adapted from unslop by Damir Sokolovsky (@heydamir), CC BY 4.0, https://github.com/heydamir/unslop."
---

# web-design

## First, once per product

- No tokens yet, or the user asked for a new look: read `references/inspiration.md` and take principles from two to four known brands, never a copy.
- Then stop and ask the user for example sites, colors and character. Bring a proposal.
- Put the answer into the tokens of the app. Write no design document.
- Tokens exist and nobody asked for a new look: build with them and do not ask again.

## Rules

- Spacing on a 4px grid. Same thing, same size.
- One neutral ramp, three text roles, one accent used rarely, hairline borders.
- System font or one self-hosted font. Weight at most 600.
- Sentence case. Tabular figures for numbers in columns.
- Short labels without a full stop.
- Roomy. A list shows one item per line.
- Motion names its properties, uses one easing and has a purpose.
- An application stays calm and flat.
- A landing page is exempt for its background only: skill `landing-page`.
- Text follows skill `writing`. German: read its `references/german.md` first.

## Never

- In an application: gradients, glows, patterns behind content.
- Anywhere: gradient text, glass, colored shadows, blobs.
- Emoji, sparkle icons, badges without information.
- Uppercase labels, italic for emphasis.
- Greetings.
- Invented features, data or numbers.
- External fonts, a CDN.
- `transition-all`, pulsing, cards that scale on hover.

## Check

- Render light, dark and phone width. Look at the result.
