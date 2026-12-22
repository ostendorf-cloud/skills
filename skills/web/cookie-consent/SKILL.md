---
name: cookie-consent
description: "Rules for cookies and consent on a site: what loads before a choice, the banner, refusing, withdrawing, remembering. Use when adding a cookie, browser storage, a cookie banner or anything that needs consent."
license: Apache-2.0
---

# cookie-consent

No legal advice. Sources and what needs a lawyer: `references/requirements.md`.

## When

- Storage strictly needed for what the visitor asked for, such as a session: no consent.
- Everything else that stores on or reads from the device: consent first.
- Nothing needs consent: no banner.

## Before a choice

- Nothing that needs consent loads, stores or sends. Its script element is not in the HTML.
- No answer is a refusal.

## Banner

- "Accept" and "Refuse" are on the first layer, side by side, with the same size, color and weight. Each is one click.
- Nothing is preselected. Several purposes: one choice each.
- The first layer names who stores what, why, how long, who receives it and how to withdraw, and links the privacy page.
- It covers no content and blocks nothing.
- Every text exists in every language of the site: skill `i18n`.
- Everything works by keyboard, with visible focus. The banner is a named region.

## Remember

- Store the choice, its date and the version of the text. No ID.
- Keep a refusal as long as a consent: 6 months. Then ask again.
- A new purpose or recipient raises the version and asks again.
- Keep old texts.

## Withdraw

- The footer of every page has a "Cookie settings" button that opens the same choice.
- Withdrawing works at once: requests stop, cookies and storage of that purpose are deleted.

## Never

- Wording that pushes, a hidden or paler refusal.
- Legal text of your own. Ask the user.

## Check

- A browser test for no choice, refuse, accept, reload and withdraw compares requests, cookies and storage.
- The same test by keyboard only, in every language.
