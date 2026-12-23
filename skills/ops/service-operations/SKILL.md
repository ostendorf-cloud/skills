---
name: service-operations
description: "What every server process brings for operation: logs, health, metrics, shutdown. Use when creating a service or changing its start-up, logging, health or metrics."
license: Apache-2.0
---

# service-operations

## Logs

- JSON lines on stdout.
- Every request gets an ID. It is in every log line of the request and in the response header `X-Request-ID`.
- Caller's request ID, request log levels, shutdown details: `references/http-server.md`.
- With a trace context, log lines carry top-level `trace_id` and `span_id`.
- Levels: `error` needs a person, `warn` may need one, `info` is a state change, `debug` is off by default.

## Health

- `/healthz`: the process lives. Checks nothing else.
- `/readyz`: the process can serve, for example the database answers.
- Both without sign-in.

## Metrics

- One instrumentation for metrics and traces: the OpenTelemetry SDK. It serves Prometheus format under `/metrics` on its own port.
- Requests by route template and status, duration as a histogram, plus the counters of the domain.
- Names, labels and histogram kind: `metrics`.
- OTLP only when `OTEL_EXPORTER_OTLP_ENDPOINT` or the signal's endpoint variable is set.
- `service.name` has a default, `service.instance.id` is unique per process. `OTEL_*` overrides both.

## Life cycle

- On `SIGTERM`: fail `/readyz`, wait a drain delay, stop accepting, finish running requests within a deadline, flush telemetry, close connections, exit 0.
- The process is stateless. State lives in the database or a declared volume.
- Every outgoing call has a timeout.
- At start the process retries its dependencies with a pause between tries. It exits with an error only when a deadline passes.
- Everything stateful has a documented backup and restore.

## Never

- A secret, a token, a cookie or personal data in a log line or a metric label.
- An unbounded label value such as an ID.
- A log file written by the process.

## Check

- Start, call both health endpoints, send `SIGTERM` and see exit code 0.
