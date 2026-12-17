---
name: ui-components
description: "How a web app uses the shared UI library: dependency, tokens, variants, icons. Use when a screen needs a control or a component."
paths: "**/components/**/*.vue, **/pages/**/*.vue, **/layouts/**/*.vue"
license: Apache-2.0
---

# ui-components

- One shared UI library serves every web app. It lives in its own repository: skill `ui-library`.
- The app depends on the package and extends its Nuxt layer. Renovate raises the version.
- `.npmrc` in the repository maps the scope to the registry and holds no credential. The token is user-level configuration.
- The layer of the library registers its own Tailwind source.
- The app sets its brand by overriding tokens, never components.
- Need a control: look in the library first.
- Missing: add it to the library, release, then use it.
- Change the look through a variant prop.
- A component of the app is a composition of library components for one screen or feature.
- Tailwind classes in an app are for layout and spacing only.
- Icons come from one set (example: Lucide), one size, one stroke.

## Never

- A copy of a library component in an app.
- A second component library.
- A general control built in the app.
- `<style>` blocks or pixel font sizes in an app.
- A `div` with a click handler in place of a button or a link.

## Check

- The changed view is looked at in light and dark, with keyboard only.
