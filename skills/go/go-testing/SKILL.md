---
name: go-testing
description: "Rules for Go tests: standard library, table driven, fakes by hand, real database. Use when writing or changing a Go test."
paths: "**/*_test.go"
license: Apache-2.0
---

# go-testing

- Package `testing` only. Compare with `go-cmp`.
- Table tests with `t.Run` when one function has several cases.
- Test behavior through the exported API of the package.
- When the module path ends in another name than the package, the test stays in that package, not in `<package>_test`.
- A fake is written by hand behind a small interface. It refuses a call it does not know and returns only what was asked for.
- Database code runs against a real PostgreSQL in a container.
- A test reaches a state through the code that makes it. SQL only for a state no current code makes.
- HTTP handlers run through `httptest` with the real router.
- Check the answer of every request, in set-up too.
- A test of a refusal checks the reason, not only that it was refused.
- Time, randomness and IDs are injected, not read from the system.
- `t.Helper()` in every helper. `t.Cleanup` instead of `defer` for shared set-up.
- `t.Parallel()` when the test shares no state.
- Run with `-race`. It needs cgo and a C compiler such as `gcc`.
- Only where no C compiler exists: run `go test -count=2 ./...`, leave the race run to CI and say so.

## Never

- `testify`, mock generators, assertion libraries.
- A test that asserts calls on a mock instead of a result.
- `time.Sleep` to wait. Poll with a deadline or use a channel.
- A pause as proof that nothing happened. Wait for a signal that comes only after it would have happened.
- A test that needs the internet or another test's leftovers.
- A skipped test without a linked reason.

## Check

- `go test -race -count=2 ./...` passes.
