---
name: metrics
description: "Rules for Prometheus metrics: names, units, labels, cardinality, histograms, recording rules. Use when adding or changing a metric, a label or a recording rule."
license: Apache-2.0
---

# metrics

Which metrics a service exposes and what never goes into a label: `service-operations`.

## Names

- An instrument is `<application>.<what>`, with a description and, except `_info`, a unit. The prefix is one word. A shared metric keeps its OpenTelemetry name: `http.server.request.duration`.
- One quantity and one unit per metric.
- Exported names use plural base units: `seconds`, `bytes`. A percentage is a `ratio` from 0 to 1.
- The translation adds unit and `_total`. Never write them into the instrument: `references/opentelemetry.md`.
- Export an event's time as `_timestamp_seconds`, not the time since it.
- Version data: a gauge with value 1 and suffix `_info`.

## Labels

- A dimension is a label, not part of the name.
- Split a metric whose sum and average over all labels mean nothing.
- Set every series known at start to 0.
- Cardinality: label combinations of one metric on one target, without `le`.

| Cardinality | Rule |
|---|---|
| below 10 | normal |
| 10 to 100 | a handful of metrics in the system, such as requests by route |
| above 100, or able to grow there | remove a label or use logs |

## Histograms

- The service exposes classic buckets, with a boundary at every latency target.
- Prometheus derives the native histogram: `references/opentelemetry.md`.

## Recording rules

- Name: `level:metric:operations`, such as `job:shop_orders_created:rate5m`. `rate()` removes `_total`.
- Aggregate with `without`, not `by`.
- A ratio: aggregate numerator and denominator, then divide.

## Never

- A metric name built at run time.
- An average of averages or of ratios.
- A summary where instances are aggregated.

## Check

- `promtool check metrics` on the output of `/metrics` reports nothing except `go_goroutine_count` (OpenTelemetry name, suffix `_count`).
- Count the series of each new metric.
