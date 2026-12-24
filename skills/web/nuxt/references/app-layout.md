# App layout

## Folders

- `app/` holds `pages`, `layouts`, `components`, `composables`, `stores`, `utils`, `plugins`, `middleware` and `assets`.
- `i18n/locales/<tag>.json` holds one file per locale.
- `tests/*.test.ts` run with Vitest.
- `e2e/*.spec.ts` run with Playwright against a mock API and the built site served by `static-server`.

## `nuxt.config.ts`

- `ssr: false`.
- `extends` the shared UI layer (skill `ui-components`).
- App tokens live in `app/assets/css/app.css`, listed in `css`.
- `nitro.compressPublicAssets: true`, because `static-server` compresses nothing per request and serves the `.gz` and `.br` files.
- `devServer.host: '127.0.0.1'`.

## `packages/api-client`

- `scripts/generate.ts` writes `src/schema.d.ts` from the OpenAPI file with `openapi-typescript`.
- `--check` writes nothing and exits non-zero when the file is stale.
- Generating again changes no file.
- `src/index.ts` exports the client factory built on `openapi-fetch`, `ApiError` with `code`, `status` and the problem body, a converter to `ApiError`, and the enums of the spec.
- Never edit `src/schema.d.ts`.

## Server data

- Every server read is a Pinia Colada query in `composables/useQueries.ts`.
- A live event invalidates the queries under a key root.
- After a reconnect, all queries are invalidated.

## Runtime settings

- `utils/runtime-settings.ts` fetches `config.json` below `app.baseURL` with `cache: 'no-store'`, validates it and throws a typed error on bad input.
- A plugin that runs first loads it before mount, provides the settings and builds the API client from them.
- A load failure is a fatal error page.
