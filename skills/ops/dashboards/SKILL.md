---
name: dashboards
description: "Rules for Grafana dashboards as code: JSON in the repository, provisioning, variables, panels, review. Use when adding, changing or reviewing a dashboard."
license: Apache-2.0
---

# dashboards

## Files

- A dashboard is a JSON file in version control. The project decides the place: with the service, or central. Each dashboard has one place.
- One tool delivers it to Grafana, no second one.
- It is read-only in Grafana: `allowUiUpdates: false` in file provisioning.
- To change it, edit in the browser, export the JSON and commit it.
- `uid` is set by hand, unique in the Grafana instance, and never changes. Remove `id`.
- The title is unique in its folder.

## Content

- One dashboard answers one question. The description says which.
- A service: rate, errors, duration. A resource: use in percent, saturation, errors.
- The most important panels are at the top.
- The data source is a variable, used by every panel and every other variable.
- `job` and `instance` are variables. No copy of a dashboard per service or environment.
- Every panel has a title, a description and a unit.
- `rate()` uses `$__rate_interval`.
- An expensive query is a recording rule: `metrics`.

## Review

- The pull request shows a screenshot of every changed dashboard with real data.
- A screenshot shows no host name, address, customer name, personal data or secret. In a public repository its data comes from a test environment.
- Remove a dashboard nobody uses.

## Never

- A dashboard that exists only in Grafana, except a trial.
- A fixed data source `uid`, a host name or a secret in the JSON.

## Check

- Each its own `check:<name>`: `dashboard-linter lint --strict` for each file, and no `uid` twice.
- An exception of the linter is in its configuration file, with a reason.
- The linter knows Prometheus queries. Review other data sources by hand.
