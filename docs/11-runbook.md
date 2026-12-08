# 11. Runbook

Operational reference for the deployment in **ap-south-1**. Alarm detection and recovery were exercised on **dev** on 2026-12-08 ([game day](GAMEDAY.md)). Console paths below use `prod`; substitute `dev` as needed.

## Where to look

| Need | Console path |
|---|---|
| Is the aggregator running? | CloudWatch → Log groups → `/aws/lambda/wfa-prod-aggregator` |
| API errors / latency | CloudWatch → Metrics → ApiGateway → `wfa-prod-api` |
| Lambda errors | Lambda → `wfa-prod-<function>` → Monitor tab |
| Alarms | CloudWatch → Alarms |
| Data | DynamoDB → Tables → `wfa-prod-analytics` → Explore items |
| Spend | Billing and Cost Management → Free Tier / Budgets |
| Users and groups | Cognito → User pools → `wfa-prod-users` |

## Alerts and first response

| Alarm | Meaning | First steps |
|---|---|---|
| `aggregator-no-success-26h` | Daily job missed | Check EventBridge Scheduler target and Lambda logs; inspect DynamoDB throttling; then re-run the aggregator with `{}` |
| `lambda-errors-<fn>` | A function errored | Open its log group and inspect the stack trace; if caused by a release, roll back using the previous approved version tag |
| `api-5xx` | Server errors | Check the API Lambda logs and DynamoDB throttling metrics |
| Budget alert | Spend appeared | Pause further deployment changes; use Billing/Cost Explorer to identify the service and follow the reviewed cleanup procedure. Do not delete stateful resources as an ad hoc response |

## Recovery procedures (exercised on dev)

- **Aggregator failed:** fix the cause, wait 10 minutes after the last run, then `aws lambda invoke --function-name wfa-<env>-aggregator --cli-binary-format raw-in-base64-out --cli-read-timeout 200 --payload '{}' out.json`. Back-to-back runs exhaust write capacity and time out.
- **Function code changed outside the pipeline:** the deploy workflow will *not* notice. Run `bash scripts/package.sh`, then `aws lambda update-function-code --function-name wfa-<env>-<function> --zip-file fileb://build/<function_name>.zip`.

## Common tasks

- **Generate the deterministic synthetic dataset locally:** run `make seed`. This invokes `python data/seed.py --dry-run`, prints a local summary and checksum, and makes no AWS calls or DynamoDB writes. It is not a deployed reseed operation.
- **Re-run aggregation after deployment:** Lambda → `wfa-<env>-aggregator` → Test → event `{}` (or an approved `as_of` date). Use only after the deployed handler and environment have been verified.
- **Add a dashboard user after Cognito deployment:** Cognito → user pool → Users → Create user; then Groups → add the user to `HR_Admin` or `Leadership`.
- **Roll back production after deployment:** Actions → deploy → Run workflow → choose `prod`; select a previously approved `v*` tag in “Use workflow from”. The `prod` GitHub Environment must require the project lead's manual approval. This procedure is not executable until Phase 8–10 OIDC and environment setup is complete.
- **Clean up dev:** do not run `terraform destroy` ad hoc. Use only a reviewed Phase 9 cleanup plan and an approved Terraform plan. Preserve the Terraform state bucket/state and do not delete stateful resources without explicit, resource-specific approval.

## Disaster recovery and reseeding

The source data is synthetic and deterministic, and there are no backups or PITR in the v1 cost design. Recovery is a reseed: `python3 scripts/load_seed.py <env> --replace`, which also runs the aggregator. See [dev operations](16-dev-operations.md).
