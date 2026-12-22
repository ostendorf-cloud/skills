---
name: alerts
description: "Rules for alert rules in Prometheus and Grafana: what wakes a person, severity, runbooks, burn rates, tests with promtool. Use when adding or changing an alert, its routing or its runbook."
license: Apache-2.0
---

# alerts

## What gets an alert

- Every alert needs an action by a person. Otherwise it is a dashboard panel.
- Label `severity` has two values: `critical` wakes a person, `warning` waits for working hours.
- `critical` is a symptom users notice, or a resource about to run out and cause one, such as a disk or a certificate.
- Other causes are `warning` or a panel.
- One symptom pages once, as high in the stack as possible.
- A batch job alerts when its last success is older than two full runs.
- One alert always fires, without `severity`. An outside check reports when it stops.

## The rule

- Rules are files in version control. The project decides the place, with the service or central. Each rule has one place.
- Prometheus evaluates rules on Prometheus data. A Grafana-managed rule, provisioned from a file, is for other data sources.
- Name in CamelCase. A label names the owner.
- Annotations: `summary`, `description`, `runbook_url`. The base address of the runbooks is configuration.
- A runbook has: meaning, impact, diagnosis, mitigation.
- One rule covers all instances through labels.
- `for` against blips, `keep_firing_for` against flapping.
- With an SLO, alert on the burn rate, without `for`: `references/burn-rate.md`. Without one, use a threshold.

## Tests

- Every alert has two `promtool` cases: it fires with the expected labels and annotations, and stays silent below the threshold.
- `promtool` cannot test a Grafana-managed rule. The pull request says how it was seen firing.

## Never

- An alert without a runbook.
- A severity for information only.

## Check

- Each its own `check:<name>`: `promtool check rules --lint=all --lint-fatal` and `promtool test rules`.
- `promtool` reads plain rule files. Extract them from a Kubernetes object or template first.
