# Service layout

- `cmd/<program>/main.go` wires a `cobra` root with the subcommands `serve`, `migrate`, `healthcheck` and `version`.
- `signal.NotifyContext` catches `SIGTERM` and `SIGINT`. Call its `stop` right after the first signal, so that a second one ends the process.

## `internal/config`

- `const Prefix = "<NAME>_"`.
- `Load(getenv)` returns a validated `Config`. The process exits on error.
- A secret can also be read from `<NAME>_FILE`.
- A `Secret` type whose `String`, `GoString`, `LogValue` and `MarshalText` return `[redacted]`.

## `internal/httpserver`

- `http.ServeMux` with method patterns. It answers 404 and 405 as plain text: write a problem instead and keep its `Allow` header.
- Middleware from outside in: `otelhttp`, request ID, recover, logging, host check, CORS, origin check, authentication, body limit, route, mux.
- `ReadHeaderTimeout` 10s, `IdleTimeout` 2m, and a body read timeout.
- Mount a route by hand only for streams and websockets that the generator skips.
- Validate requests against the embedded spec.

## `internal/telemetry`

- Sets up metrics and the log handler, and returns the shutdown function of the provider: `telemetry.md`.

## `internal/api/gen`

- Holds the `oapi-codegen` output from `api/oapi-codegen.yaml`.
- Generate `models`, `std-http-server`, `strict-server` and `embedded-spec`.
- Never edit it.

## `internal/problem`

- `Error{Code, Status, Title, Detail, Fields, Err}`.
- One table `StatusByCode`, keyed by the error-code enum of the spec.
- A handler returns a `problem.Error`. The edge writes it as `application/problem+json`.
- `Err` is logged and never sent.
- A test keeps the table in step with the spec.

## `internal/db`

- `Connect` waits for the database for a bounded time.
- `Migrate` runs `goose` over `//go:embed migrations` and takes an advisory lock.
- Queries live in `internal/db/queries/*.sql`, the generated code in `internal/db/sqlcgen`.
- A transaction helper.

## `internal/<domain>/handlers.go`

- Implements its part of the strict interface and converts between generated and domain types.
- The logic lives in the domain package.

## Other skills

- Health, metrics and shutdown: `service-operations`. Schema rules: `postgres`. API shape: `http-api`.
