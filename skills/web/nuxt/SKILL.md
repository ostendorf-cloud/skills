---
name: nuxt
description: "Structure, data, lint and test rules for a Nuxt frontend. Use when writing or changing a Nuxt app, a Vue component or a composable."
paths: "**/nuxt.config.ts, **/*.vue, apps/**/*.ts, **/composables/**/*.ts"
license: Apache-2.0
---

# nuxt

## Structure

- Nuxt 4 with the `app/` directory. Package manager `pnpm`.
- A pure frontend sets `ssr: false`. No `server/` directory, no Nitro routes.
- TypeScript strict. `<script setup lang="ts">` only.
- Pages are thin. Logic lives in composables.
- Components get data through props and report through events.
- Settings that differ per deployment load at runtime, not at build time.

## Data

- API types and client are generated from the OpenAPI file.
- Server data goes through a query library (example: Pinia Colada).
- Pinia holds client state only, such as the session.

## Lint

- ESLint with `@nuxt/eslint`, Prettier for format, `vue-tsc` for types.

## Tests

- Vitest for composables and logic.
- A component test only when the component has logic (`@nuxt/test-utils`).
- A few Playwright tests for the main paths, against the real API with test data.
- Select by role and label.

## Never

- `any`, `@ts-ignore`. `@ts-expect-error` without a reason.
- Options API.
- `fetch` or the API client called inside a component.
- A hand-written type for an API object.
- Snapshot tests. CSS class selectors in tests.
- A second library for a job one already does. Read `package.json` first.

## Check

- The app builds as static files.
