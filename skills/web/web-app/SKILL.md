---
name: web-app
description: "Behavior every view of a web app has: states, URL, phone width, shell, sign-in, accessibility, live data. Use when building or changing a page or a view."
paths: "**/pages/**/*.vue, **/layouts/**/*.vue, **/components/**/*.vue"
license: Apache-2.0
---

# web-app

## Every view

- Four built states: loading as a skeleton, empty with the next step, error with retry, content.
- Filter, selection, tab and page are in the URL. Reload and a shared link show the same thing.
- Works from 360px width.
- A destructive action asks in a dialog of the app and names what is lost.
- A save shows its result. A failed save keeps the input.
- Live data arrives by server-sent events or a websocket, not polling.
- Visitor statistics: skill `statistics`.

## Page frame

- Same order on every page: title with the primary action beside it, then intro, then filters.
- A detail page has its back link above the title.
- For page widths and field layout, follow skill `web-design`.

## Shell

- Before building or changing the shell, the settings page or a page without the shell (sign-in, errors): read `references/shell.md`.

## Accessibility, WCAG 2.2 AA

- Everything works with the keyboard, in a sensible order.
- First focus stop: a skip link to `main`. After a page change, the `h1` gets focus. Both have `tabindex="-1"`.
- Focus is visible. A dialog traps focus and returns it.
- Every control has a name. An icon-only control has a label.
- A state has text or an icon, not only a color.
- Hit targets at least 24px, 44px on a phone.
- Survives 200 % text size. Respects `prefers-reduced-motion`.

## Never

- `alert`, `confirm` or `prompt` of the browser.
- State that a reload loses without warning.
- A table that scrolls the page sideways on a phone.

## Check

- The Playwright tests run `axe` on the view with no finding.
- Use the view once with the keyboard only.
