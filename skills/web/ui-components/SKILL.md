---
name: ui-components
description: "Rules for the shared UI package and for using its components in apps. Use when a screen needs a control, or when adding or changing a component."
paths: "packages/ui/**, **/components/**/*.vue, **/pages/**/*.vue, **/layouts/**/*.vue"
license: Apache-2.0
---

# ui-components

## Where

- One shared package holds every component and every design token: `packages/ui`, a Nuxt layer.
- Components follow shadcn-vue: Reka UI primitives, Tailwind, variants with `cva`.
- App, documentation site and landing page extend the package.

## Using

- Need a control: look in the package first.
- Missing: add it to the package in its own pull request, then use it.
- Change the look through a variant prop.
- Tailwind classes in an app are for layout and spacing only.
- Icons come from one set (example: Lucide), one size, one stroke.

## A component in the package

- Works with keyboard. Has a visible focus ring.
- Takes its label from the caller. Holds no text of its own.
- Uses tokens only. Works in both themes.
- Has every state it can be in.

## Never

- Change a component of the package inside a feature pull request.
- A second component library.
- A copy of a component in an app.
- `<style>` blocks or pixel font sizes in an app.
- A `div` with a click handler in place of a button or a link.

## Check

- The new or changed component is looked at in light and dark, with keyboard only.
