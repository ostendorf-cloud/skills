---
name: go
description: "Layout, code, configuration and dependency rules for Go. Use when writing or changing Go code or go.mod."
paths: "**/*.go, **/go.mod, **/.golangci.yaml"
license: Apache-2.0
---

# go

## Layout

- `cmd/<program>/main.go` wires only. Everything else lives in `internal/<domain>/`.
- Packages by domain (`task`, `workflow`), never by layer (`handlers`, `models`).
- One module per repository, at the root.

## Code

- An endpoint starts in the OpenAPI file, a query in a `.sql` file: skills `http-api`, `postgres`.
- `context.Context` is the first parameter of everything that does I/O.
- Wrap an error with `%w` and context. Handle it or return it, never both.
- Log with `log/slog` as JSON. Fields, not sentences.
- Interfaces are small and defined where they are used.
- Format with `gofumpt` and `goimports`.
- Lint with `golangci-lint`: `errcheck`, `govet`, `staticcheck`, `revive`, `gosec`, `errorlint`, `bodyclose`, `sqlclosecheck`, `contextcheck`, `gocritic`, `misspell`, `ineffassign`, `unused`, `exhaustive`, `noctx`, `sloglint`, `unconvert`, `unparam`.

## Configuration

- Server: environment variables with one prefix, read once at start into a struct, validated. Exit on error.
- A secret is also readable from the file named in `<NAME>_FILE`.
- CLI: flags, an optional config file, environment as fallback.

## Version

- Every program has the flag `--version` and the subcommand `version`, both with the output and exit code in `references/version.md`.

## Dependencies

- Standard library when it does the job. A widespread library when it saves real code.
- One library per job. Read `go.mod` before adding a second.
- Examples: `net/http` or `chi` for routing, `cobra` for a CLI, `caarlos0/env` for configuration, `pgx` and `sqlc` for the database, `goose` for migrations, `oapi-codegen` for the API, `go-cmp` in tests.

## Never

- `pkg/`, `utils/`, `common/`, `helpers/`.
- `panic` outside start-up in `main`.
- A secret or token in a log line or an error.
- `//nolint` without linter name and reason.
- Global mutable state. `init()` with side effects.

## Check

- `task check` passes.
