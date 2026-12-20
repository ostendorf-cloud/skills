# Privacy report

- `privacy.yaml` at the repository root.
- The central privacy page reads it to list the processing of the site.

## Schema

- `hosting`: `provider`, `country`.
- `logs`: `fields` (list), `retention_days`.
- `forms[]`: `fields`, `purpose`, `recipient`, `retention`.
- `third_parties[]`: `name`, `purpose`, `data`, `country`, `legal_basis`.
- `storage[]`: `key` (cookie or `localStorage` key), `purpose`, `duration`, `necessary` (`true` or `false`).
- Write an empty list as `[]`. Never leave a key out.

## Example

```yaml
hosting:
  provider: Example Hosting
  country: DE
logs:
  fields: [time, path, status, user_agent]
  retention_days: 7
forms: []
third_parties:
  - name: Example Maps
    purpose: Map of the office
    data: [ip_address]
    country: US
    legal_basis: consent
storage:
  - key: theme
    purpose: Remember the color mode
    duration: 1 year
    necessary: true
```

## Check

- Every origin in the CSP, except the site itself, has a `third_parties` entry.
- Every cookie and `localStorage` key the site writes has a `storage` entry.
