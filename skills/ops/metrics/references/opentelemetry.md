# OpenTelemetry names and histograms

## Names

| Instrument, unit | Name in Prometheus |
|---|---|
| `http.server.request.duration`, `s` | `http_server_request_duration_seconds` |
| its labels | `http_request_method`, `http_response_status_code`, `http_route` |
| request counter | `http_server_request_duration_seconds_count` |
| `shop.orders.created`, `{order}` | `shop_orders_created_total` |
| `shop.run.duration`, `s` | `shop_run_duration_seconds` |
| `shop.cache.usage`, gauge, `1` | `shop_cache_usage_ratio` |
| `shop.build.info`, gauge, no unit | `shop_build_info` |
| `go.goroutine.count` | `go_goroutine_count` |

The names are the same on a scrape of `/metrics` and over OTLP into Prometheus. An OTLP backend that does not translate keeps the dotted names.

## Units

- `s` for seconds, `By` for bytes, `1` for a ratio.
- `{thing}` for a count, such as `{order}`.
- No unit for `_info`. With the unit `1` the name becomes `shop_build_info_ratio`.
- The exporter adds the unit and `_total` to the name.

## Translation

Use `UnderscoreEscapingWithSuffixes`, the default. It gives the same names on both ways.

## Histograms

An SDK histogram is classic or exponential, never both:

- Two views on one instrument lose one without a warning.
- An exponential histogram alone leaves a default scrape with only the `+Inf` bucket.

The service uses explicit buckets, and Prometheus derives the native histogram with custom buckets (NHCB). It has the same buckets, so it is not more precise than the classic one.

| Way | Prometheus setting | Result |
|---|---|---|
| Scrape | `convert_classic_histograms_to_nhcb: true` and `always_scrape_classic_histograms: true` | classic and native series |
| OTLP | `otlp.convert_histograms_to_nhcb: true` | native series |

## One way for each Prometheus

A Prometheus takes a service's metrics by scrape or by OTLP. With both it stores everything twice.
