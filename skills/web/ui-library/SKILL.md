---
name: ui-library
description: "Rules inside the repository of the shared UI library: upstream shadcn-vue components, own components, updates, releases. Use when adding, changing or updating a component of the library."
paths: "**/components/ui/**, **/components/custom/**, **/components.json"
license: Apache-2.0
---

# ui-library

## Layout

- The library is a Nuxt layer that ships its source files, with the components and neutral default tokens.
- It is published to the package registry of the organisation, under its scope.
- Components follow shadcn-vue: Reka UI primitives, Tailwind, variants with `cva`.
- Upstream shadcn-vue components live in `components/ui/` and stay unmodified.
- Own components live in `components/custom/`.
- An upstream component with fixed text is wrapped in `components/custom/`. The text becomes a prop.

## Updates and releases

- A scheduled job overwrites the upstream components with the pinned CLI and opens a pull request with an app token, so the checks run.
- A changed prop or a removed component is a major version.

## An own component

- Works with keyboard. Has a visible focus ring.
- Takes its label from the caller. Holds no text of its own.
- Uses tokens only. Works in both themes.
- Has every state it can be in.
- Has a page in the preview of the library that shows every variant and state.

## Never

- Edit a file in `components/ui/` by hand.
- A colour, font or radius of one product in the library. The app overrides tokens.
- Business logic or an API call in a component.

## Check

- The new or changed component is looked at in light and dark, with keyboard only.
