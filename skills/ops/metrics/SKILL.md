---
name: metrics
description: "Rules for Prometheus metrics: names, units, labels, cardinality, histograms, recording rules. Use when adding or changing a metric, a label or a recording rule."
license: Apache-2.0
---

# metrics

Which metrics a service exposes and what never goes into a label: `service-operations`.

## Names

- `<application>_<what>_<unit>` in snake case. The prefix is one word. A shared metric keeps its common name: `http_request_duration_seconds`.
- One quantity and one unit per metric.
- Base units, plural, as suffix: `seconds`, `bytes`. A percentage is a `ratio` from 0 to 1.
- A counter ends in `_total`, after the unit: `process_cpu_seconds_total`.
- Export the time of an event as `_timestamp_seconds`, not the time since it.
- Version data: a gauge with value 1 and suffix `_info`.

## Labels

- A dimension is a label, not a part of the name.
- Split a metric whose sum and average over all labels mean nothing.
- Set every series known at start to 0.
- Cardinality: label combinations of one metric on one target, without `le`.

| Cardinality | Rule |
|---|---|
| below 10 | normal |
| 10 to 100 | a handful of metrics in the system, such as requests by route |
| above 100, or able to grow there | remove a label or use logs |

## Histograms

- Expose native and classic together when the client library can, else classic.
- Prometheus 3.8 or later scrapes both with `scrape_native_histograms: true` and `always_scrape_classic_histograms: true`.
- Classic buckets have a boundary at every latency target.

## Recording rules

- Name: `level:metric:operations`, such as `job:http_requests:rate5m`. `rate()` removes `_total`.
- Aggregate with `without`, not `by`.
- A ratio: aggregate numerator and denominator, then divide.

## Never

- A metric name built at run time.
- An average of averages or of ratios.
- A summary where instances are aggregated.

## Check

- `promtool check metrics` on the output of `/metrics` reports nothing.
- Count the series of each new metric.
