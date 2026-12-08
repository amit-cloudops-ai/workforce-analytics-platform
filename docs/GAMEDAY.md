# Game day, 2026-12-08 (dev)

Failures were injected on purpose in `wfa-dev`. Times are UTC and come from CloudWatch alarm history. Alarms notify the `wfa-dev-alerts` SNS topic (email).

| Scenario | How it was injected | Detected | Time to detect | Recovered |
|---|---|---|---|---|
| Aggregator fails | Invoked with `{"as_of":"game-day-bad-input"}` at 04:53 | `lambda-errors-aggregator` 04:54:44 | about 80 s | Re-run with `{}`; OK 04:59:44 |
| Broken release / API 5xx | Replaced `api-org` code with one that raises; 10 requests returned 500 | `api-5xx` 04:54:33, `lambda-errors-api-org` 04:54:43 | about 1 min | Code restored 04:58:12; OK by 05:03:43 |
| Invalid or expired token | Garbage, forged-expired and tampered JWTs | HTTP 401 at the authorizer | immediate | No alarm expected |
| DynamoDB write throttling | Aggregator run three times back to back | Third run hit the 120 s timeout; `lambda-errors-aggregator` 05:01:44 | about 2 min after the timeout | Waited, re-ran; OK 05:09:44 |
| Daily job missing | Observed before the first run on 2026-12-07 | `aggregator-no-success-26h` in ALARM 12:26 | n/a | OK 17:26 after the first successful run |

The dashboard's health widget showed the injected errors:

![System health during the game day](img/gameday-health.png)

## Also verified

- A repeat aggregation after the capacity recovered produced identical `analytics` (579 rows, health rows excluded) and `attrition_risk` (80 rows) content.
- Since 2026-12-07 the `analytics` table recorded about 11,200 write throttle events (seeding and aggregation) and no read throttles; writers back off and retry.

## Findings

1. **Re-running the deploy workflow did not repair hand-edited Lambda code.** Terraform reported "No changes" while the API still returned 500. Fixed by uploading the built zip. Issue [#126](https://github.com/amit-cloudops-ai/workforce-analytics-platform/issues/126).
2. **Rapid aggregator re-runs time out.** Wait at least 10 minutes between manual runs. Issue [#127](https://github.com/amit-cloudops-ai/workforce-analytics-platform/issues/127).

## Not covered

- Rollback of a bad release made through Git (redeploying an earlier tag) was not exercised.
- The token test used a forged expiry; a real Cognito token was not left to expire.
- Alarm evidence is the alarm history above; no console screenshots were taken.
