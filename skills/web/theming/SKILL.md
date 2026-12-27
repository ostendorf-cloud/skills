---
name: theming
description: "Rules for light, dark and system theme through design tokens. Use when adding a color, a token, a theme switch or any styled element."
paths: "**/*.css, **/*.vue"
license: Apache-2.0
---

# theming

- Three choices: light, dark, system. Default is system.
- Nuxt: `@nuxtjs/color-mode`. The choice is stored.
- The right theme is set before first paint.
- The control is one icon button that shows the current setting.
- Light, dark and system each have an icon of their own. System is not the resolved light or dark.
- A switch updates the icon at once. After a reload the first paint has the stored icon: no flash, no hydration mismatch.
- A prerendered page holds all three icons. An attribute on `html`, such as `data-theme-preference`, selects the visible one in CSS. Without it, system shows.
- A script file in the head, not inline, sets the attribute from the stored choice before first paint. The control updates it on each switch.
- The label names the current choice only after mount: the build does not know it.
- Colors are semantic CSS variables: `background`, `foreground`, `muted`, `border`, `accent`, `destructive`.
- Each variable has a light and a dark value, in one token file of the repository.
- Landing page, docs and app of a product import it. It overrides the UI library defaults.
- A component names the role, never the color.
- Radius, spacing and font sizes are tokens too.
- Contrast of text on its background: at least 4.5:1, or 3:1 from 24px.
- Borders of controls and focus rings: at least 3:1. A hairline separator is decoration and exempt.

## Never

- A hex, `rgb` or named color outside the token file.
- A palette class such as `bg-gray-100`.
- A `dark:` class on a single element in own code.

## Check

- Every changed view is looked at in light and in dark.
- Compute the contrast of each new pair and report it.
