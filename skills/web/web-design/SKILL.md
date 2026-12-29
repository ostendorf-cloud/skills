---
name: web-design
description: "Visual rules for interfaces, including familiar page patterns, wide app layouts and when to ask about the look. Use before designing or restyling any screen, component or site."
paths: "**/components/**/*.vue, **/*.css, **/pages/**/*.vue, **/layouts/**/*.vue"
license: Apache-2.0
metadata:
  credits: "Visual rules adapted from unslop by Damir Sokolovsky (@heydamir), CC BY 4.0, https://github.com/heydamir/unslop."
---

# web-design

- Use familiar patterns for common views such as sign-in, settings, tables and forms. Name the model in the plan before building, even when reusing tokens.
- Without tokens or on redesign, follow `references/inspiration.md`, propose, ask for example sites, colors, character. Save answers as tokens only.
- Otherwise reuse tokens without asking.
- Roomy, 4px grid, consistent sizes, one item per line.
- One neutral ramp, three text roles, sparse accent, hairlines.
- System or one self-hosted font, weight ≤600.
- Sentence case, short period-free labels, tabular column figures.
- Purposeful motion, named properties, one easing.
- Flat apps without gradients, glows or patterns.
- A landing page is exempt for its background only: skill `landing-page`.
- Text: skill `writing`. German: its `references/german.md` first.

## Web apps

- Fill the width beside navigation with lists, tables, boards and dashboards.
- Use the space beside detail pages and forms for related information or actions.
- When users transcribe values from a document, show that document beside the fields.
- Distribute content across wide layouts so one side does not sit empty.
- Expand the arrangement of fields while keeping each field sized to its input.
- Center running text and limit its line length for readability.

## Public sites

- Follow `references/public-sites.md`.

## Never

- Gradient text, glass, colored shadows, blobs.
- Emoji, sparkles, meaningless badges, uppercase labels, italic emphasis, greetings.
- Invented content, external fonts, CDNs.
- `transition-all`, pulsing, hover scaling.

## Check

- Inspect light, dark, phone layouts.
- Include screenshots at viewport widths of 1920px and 2560px when reviewing an app interface.
