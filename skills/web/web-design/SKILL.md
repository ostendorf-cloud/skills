---
name: web-design
description: "How a user interface gets its look: ask the user first, then fixed visual rules against generated looking UI. Use before designing or restyling any screen, component or site."
paths: "**/components/**/*.vue, **/*.css, **/pages/**/*.vue, **/layouts/**/*.vue"
license: Apache-2.0
metadata:
  credits: "Visual rules adapted from unslop by Damir Sokolovsky (@heydamir), CC BY 4.0, https://github.com/heydamir/unslop."
---

# web-design

Reuse tokens unless missing or redesign requested.
Otherwise follow `references/inspiration.md`.
Ask for example sites, colors and character.
Update only tokens.

Use roomy 4px spacing, consistent sizes.
List one item per line.
Use one neutral ramp, three text roles, sparse accent, hairlines.
Choose system or one self-hosted font (≤600).
Use sentence case, short period-free labels, tabular column figures.
Animate named properties purposefully with one easing.
Follow `writing`.
Before German, read its `references/german.md`.
Keep apps calm and flat without gradients, glows or patterns.

- A landing page is exempt for its background only: skill `landing-page`.

## Public sites

Use one card style per content type sitewide.
Prioritize by selection and order alone.
Keep pictures, names, descriptions and links inside cards.
Avoid large card gaps.
Identify each product and audience.
Share surfaces, borders, radii and type sizes across sections.
Separate topics into sections.
Rank peer headings equally.
Preview about three items per homepage collection, excluding product features.
Include actual totals in full-collection page links.
Limit pictures to useful sizes.
For unreadable details, enlarge thumbnails on click.
Allow spacious full-viewport heroes.
Name offering and audience in hero headlines (widescreen ≤72px).
Generate hero facts and numbers from data, never manually.
Keep visible footer links single-row from tablets up.
Use one accent for links and primary button.
Reserve other colors for pictures.
Separate sections with space and hairlines, never tinted bands.
Require plain backgrounds only on personal or multi-item sites.
Place tool names beside icons from one monochrome set.
Avoid colorful logos, bare names and varied tiles.
Icon sets grant no trademark rights.
Document icon sources and removal in-repo.

## Never

Invented content.
Gradient text, glass, colored shadows, blobs, emoji, sparkles, meaningless badges, uppercase labels, italic emphasis, greetings, external fonts, CDNs, `transition-all`, pulsing or hover scaling.

## Check

Inspect light, dark and phone layouts.
