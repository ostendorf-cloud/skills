# Burn-rate alerts

The burn rate is the error ratio divided by the error budget. The budget is 1 minus the SLO: 0.001 for 99.9%. A burn rate of 1 uses the budget exactly in the SLO period.

Start values for an SLO of 99.9% over 30 days:

| Severity | Long window | Short window | Burn rate | Budget used |
|---|---|---|---|---|
| `critical` | 1h | 5m | 14.4 | 2% |
| `critical` | 6h | 30m | 6 | 5% |
| `warning` | 3d | 6h | 1 | 10% |

- Both windows of a row must be above the burn rate. The short one ends the alert soon after the errors stop.
- The two `critical` rows are one alert, joined with `or`.
- Each window is a recording rule.
- No `for`: a short recovery resets it, and it delays the alert for a full outage.

```yaml
- alert: ShopErrorBudgetBurn
  expr: |
    (
      job:shop_request_errors:ratio_rate1h > 14.4 * 0.001
      and
      job:shop_request_errors:ratio_rate5m > 14.4 * 0.001
    )
    or
    (
      job:shop_request_errors:ratio_rate6h > 6 * 0.001
      and
      job:shop_request_errors:ratio_rate30m > 6 * 0.001
    )
  labels:
    severity: critical
    owner: shop
  annotations:
    summary: Shop requests fail faster than the SLO allows
    description: "The error ratio is {{ $value | humanizePercentage }}."
    runbook_url: https://runbooks.example.com/ShopErrorBudgetBurn
```

## Low traffic

At 10 requests per hour, one failed request is a burn rate of 100 for 99.9%, and it pages. Then do one of these:

- Measure related services as one.
- Add synthetic requests.
- Use a threshold on the number of failed requests instead.

Source: <https://sre.google/workbook/alerting-on-slos/>
