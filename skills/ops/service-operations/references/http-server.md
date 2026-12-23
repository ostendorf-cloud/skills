# HTTP server

## Request ID

- Keep the `X-Request-ID` of a caller only when it has 1 to 64 characters from `a-z`, `A-Z`, `0-9`, `-`, `_` and `.`. Otherwise make a new one.

## Level of the request line

One line per request, after the answer. The first row that matches decides.

| Request | Level |
|---|---|
| Status 503 | `warn` |
| Any other 5xx | `error` |
| `/healthz` and `/readyz` | `debug` |
| Everything else, also 4xx | `info` |

## Shutdown

1. The first `SIGTERM` or `SIGINT` makes `/readyz` answer 503. `/healthz` still answers 200.
2. The server accepts requests during the drain delay, so that a load balancer can take it out. The delay is a setting, and 0 turns it off.
3. The server stops accepting and finishes running requests within the deadline.
4. The last telemetry is sent within its own time limit, for example 3 s. A failed flush is logged and does not change the exit code.

- A second signal ends the process at once.
- When the server failed by itself, skip the drain delay.
- Drain delay, deadline and flush together are shorter than the time the platform gives before it kills the process.

## Test

- After the signal and during the drain delay, `/readyz` gives 503 and another request still gets its answer.
