---
status: accepted
date: 2026-12-29
---

# Test built web app images

## Context

Service checks can pass when sign-in or a browser reload of a nested route fails in the built app.

## Options

- Rely on service checks and browser tests against the development server.
- Exercise the browser against the deployed candidate images.

## Decision

Teach browser checks against built web app images in `release-candidate`. Before release, sign in and reload a deep link where the app supports those features.

## Consequences

- The release check exercises the deployed candidate in addition to the service checks.
