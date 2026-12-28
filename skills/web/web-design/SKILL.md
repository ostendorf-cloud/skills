---
name: web-design
description: "How a user interface gets its look: ask the user first, then fixed visual rules against generated looking UI. Use before designing or restyling any screen, component or site."
paths: "**/components/**/*.vue, **/*.css, **/pages/**/*.vue, **/layouts/**/*.vue"
license: Apache-2.0
metadata:
  credits: "Visual rules adapted from unslop by Damir Sokolovsky (@heydamir), CC BY 4.0, https://github.com/heydamir/unslop."
---

# web-design

- Without tokens or on redesign, follow `references/inspiration.md`, propose, ask for example sites, colors, character. Save answers as tokens only.
- Otherwise reuse tokens without asking.
- Roomy layout, 4px grid, consistent sizes, one item per line.
- One neutral ramp, three text roles, sparse accent, hairlines.
- System or one self-hosted font, weight ≤600.
- Sentence case, short period-free labels, tabular column figures.
- Purposeful motion, named properties, one easing.
- Flat apps without gradients, glows or patterns.
- A landing page is exempt for its background only: skill `landing-page`.
- Follow `writing`. German requires `references/german.md` first.

## Public sites

- One sitewide card style per content type. Prioritize by selection and order alone.
- Cards contain picture, name, description, links. Avoid large empty areas inside.
- Describe products and audiences.
- Sections share surfaces, borders, radii, type sizes.
- One topic per section, equal-rank peer headings.
- Preview ~3 items per homepage collection, excluding product features. Link actual totals to full-collection pages.
- Avoid oversized pictures. Enlarge unreadable thumbnails on click.
- Allow spacious full-viewport heroes. Headlines name offering and audience (widescreen ≤72px).
- Generate hero facts and numbers from data, never manually.
- Single-row footer links from tablets up.
- One accent for links and primary button, other colors for pictures.
- Separate sections with whitespace and hairlines, never tinted bands.
- Plain backgrounds for personal or collection sites.
- Tool lists require names beside icons from one monochrome set, without colored logos or varied tiles.
- Sets grant no trademark rights. Document source and removal in-repo.

## Never

- Gradient text, glass, colored shadows, blobs.
- Emoji, sparkles, meaningless badges, uppercase labels, italic emphasis, greetings.
- Invented content, external fonts, CDNs.
- `transition-all`, pulsing, hover scaling.

## Check

- Inspect light, dark, phone layouts.
