# Telemetry

What a service exports and when OTLP is on: `service-operations`. Names and histograms: `metrics`.

## Modules

- API and SDK: `go.opentelemetry.io/otel`.
- Ways out: `exporters/prometheus` and `otlpmetrichttp`. `github.com/prometheus/client_golang` only holds the registry of the exporter and serves it.
- Contrib: `otelhttp` and `runtime`.
- OTLP over HTTP only.
- No `autoexport`: it is experimental and sends to `localhost` without an endpoint.

## Stability

As of 2026-12-22, from the [documentation](https://opentelemetry.io/docs/languages/go/) and the `versions.yaml` of [opentelemetry-go](https://github.com/open-telemetry/opentelemetry-go/blob/main/versions.yaml) and [opentelemetry-go-contrib](https://github.com/open-telemetry/opentelemetry-go-contrib/blob/main/versions.yaml):

- Stable (v1): API and SDK for metrics, traces and logs, and the OTLP exporters for metrics and traces.
- Not stable (v0): the Prometheus exporter, the OTLP log exporters, `otelhttp`, `runtime`, `otelslog`. Pin them exactly and expect breaking updates.

## Set-up

- One `MeterProvider`.
- Reader: the Prometheus exporter with `WithoutScopeInfo()`.
- A second reader for OTLP, only when an endpoint variable is set.
- Return the shutdown function of the provider.
- Resource: `resource.New` with `WithService()`, then `WithAttributes` with `service.name`, then `WithFromEnv()`. The later one wins. `WithService()` brings a random `service.instance.id`.

## HTTP

- `otelhttp` is the outermost middleware.
- A middleware directly around the mux adds `http.route` to the `Labeler` of `otelhttp`, after the call and without the method:

```go
func route(mux *http.ServeMux) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		defer func() {
			if r.Pattern == "" {
				return
			}
			path := r.Pattern[strings.Index(r.Pattern, "/"):]
			if l, ok := otelhttp.LabelerFromContext(r.Context()); ok {
				l.Add(attribute.String("http.route", path))
			}
		}()
		mux.ServeHTTP(w, r)
	})
}
```

- A request that a middleware rejects before the mux has no `http.route`.
- `otelhttp` also adds `url.scheme`, `network.protocol.name` and `network.protocol.version`.

## Logs

- A `slog.Handler` wrapper adds `trace_id` and `span_id`, in lowercase hex, from the context. The names come from the [OpenTelemetry specification](https://opentelemetry.io/docs/specs/otel/compatibility/logging_trace_context/).
- `WithAttrs` and `WithGroup` of the wrapper return the wrapper again. Otherwise the IDs disappear after `logger.With`.
- Set the propagator `TraceContext`, so that an incoming `traceparent` counts without own tracing.

## Gauges read from the database

The callback runs once for each reader, so twice with both ways out. Cache the value for a short time or keep the query cheap.

## Test

- A request through the whole middleware chain gives `http_route` with the route template.
- A panic gives the status 500.
- A log line has the `trace_id` of the `traceparent`.
