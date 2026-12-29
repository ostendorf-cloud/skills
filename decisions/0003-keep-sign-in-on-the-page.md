---
status: accepted
date: 2026-12-29
---

# Keep sign-in on the page

## Context

People need to see the available ways to sign in and reach the provider they choose.

## Options

- Show a separate dialog for credentials or provider selection.
- Put credentials and provider choices on the same page.

## Decision

Teach inline sign-in in `web-app`. Show email and password on the page and equal-sized sign-in buttons with providers below the fields. Selecting a provider redirects immediately.

## Consequences

- Omit sign-in dialogs, duplicate language selectors and copy that repeats what the controls say.
