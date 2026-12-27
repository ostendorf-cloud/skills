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
- Show the current choice on one icon button.
- Give light, dark and system distinct icons.
- Update the icon immediately on each change.
- On reload, show the stored icon from first paint without a flash or hydration mismatch.
- Prerender all three icons.
- Use CSS to select the icon by a preference attribute on `html`, defaulting to system.
- In the head, use a script file or an inline script that meets `web-security`.
- Have the script set the attribute from storage before first paint.
- Update the attribute on each control change.
- Give the control an accessible name such as “Theme”.
- If the name includes the stored choice, add it only after mount.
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
