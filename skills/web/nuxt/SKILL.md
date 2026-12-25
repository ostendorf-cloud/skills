---
name: nuxt
description: "Structure, data, lint and test rules for a Nuxt frontend. Use when writing or changing a Nuxt app, a Vue component or a composable."
paths: "**/nuxt.config.ts, **/*.vue, apps/**/*.ts, **/composables/**/*.ts"
license: Apache-2.0
---

# nuxt

## Structure

- Nuxt 4 with the `app/` directory. Package manager `pnpm`: `references/pnpm.md`.
- An app sets `ssr: false`. No `server/` directory, no Nitro routes. Layout: `references/app-layout.md`.
- A public site is prerendered: `references/prerendered-site.md`.
- TypeScript strict. `<script setup lang="ts">` only.
- Pages are thin. Logic lives in composables.
- Components get data through props and report through events.
- Runtime settings of an app come from `config.json` (`runtime_config` of `static-server`, skill `container-images`), never `runtimeConfig` or `NUXT_PUBLIC_*`.

## Data

- The client is `openapi-fetch` on types from `openapi-typescript`, in `packages/api-client`.
- Server data goes through Pinia Colada.
- Pinia holds client state only, such as the session.

## Lint

- ESLint with `@nuxt/eslint`, Prettier for format, `vue-tsc` for types.
- Lint, type check, tests and the build run after `nuxt prepare`, which writes `.nuxt`.

## Tests

- Vitest for composables and logic.
- A component test only when the component has logic (`@nuxt/test-utils`).
- A few Playwright tests for the main paths, against a mock API and the built site on `static-server`.
- A mock answers an error exactly as the server does: status, content type and body.
- The Playwright config picks a free port for each test server once per run and passes it to the workers through `process.env`.
- An environment variable may set a test server port. Never a fixed default.
- `reuseExistingServer: false` for every test server.
- Select by role and label.

## Never

- `any`, `@ts-ignore`. `@ts-expect-error` without a reason.
- Options API.
- `fetch` or the API client called inside a component.
- Snapshot tests. CSS class selectors in tests.
- A second library for a job one already does. Read `package.json` first.

## Check

- The app builds as static files.
