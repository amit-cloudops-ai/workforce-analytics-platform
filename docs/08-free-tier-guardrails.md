# 08. Free-tier guardrails

> AWS pricing, Free Tier eligibility and account-plan terms change. **Before provisioning anything**, inspect the account's current plan, remaining credits, expiry date, region-specific service eligibility and usage quotas. Record the evidence and re-check before each deployment and monthly. Do not assume the historical 12-month Free Tier model or an always-verify current IAM, Budgets and STS pricing/limits allowance applies.

## Allowed services (and how we stay free)
| Service | Our intended usage | Cost-control assumption to verify before provisioning |
|---|---|---|
| Lambda | 5 functions, arm64, ≤512 MB | verify current account quota and regional pricing; keep requests and duration minimal |
| DynamoDB | 5 tables, **provisioned** | provisioned capacity is constrained to 25 RCU + 25 WCU total by our design; verify current pricing and free allowance |
| API Gateway (HTTP API) | 6 routes, throttled | verify current HTTP API pricing and any applicable free allowance; keep request volume low |
| S3 | 2 buckets (site, tf state), tiny | verify storage, request and transfer pricing; keep both buckets minimal |
| CloudFront | 1 distribution | verify current CloudFront free allowance and data-transfer pricing; set usage alarms |
| Cognito | 1 user pool, a handful of users | verify current Cognito feature-tier pricing and free allowance; do not enable paid features without approval |
| EventBridge Scheduler | 2 schedules | verify current scheduler pricing and free allowance |
| CloudWatch | Logs (14-day retention), metrics, ≤10 alarms, EMF custom metrics ≤10 | verify log ingestion, retention, metrics and alarm pricing |
| SNS | email alerts | verify current SNS email notification pricing and quotas |
| IAM, Budgets (≤2 free budgets), STS | | free |

## Banned (cost money or add risk)
NAT Gateway, ALB/NLB, EC2/EBS, RDS/Aurora, WAF, Secrets Manager, custom KMS keys, VPC endpoints, Lambda inside a VPC, DynamoDB on-demand mode, DynamoDB PITR/backups, DAX, X-Ray, Route 53 hosted zones, ACM Private CA, Cognito Plus features (advanced security), CloudTrail extra trails, GuardDuty/Config/Inspector/Macie, Amplify Hosting, and any service not in the table above.

## Cost controls
1. AWS Budget: cost budget **$1** with email alerts at 50% actual, 100% actual and 100% forecast; plus a Zero-Spend budget.
2. Log retention 14 days on every log group (set in Terraform).
3. Monthly 5-minute check: Billing → Free Tier usage page; Cost Explorer by service.
4. Health snapshot reads CloudWatch every **15 min** (not per user request) to avoid `GetMetricData` charges.
5. API Gateway throttling on, so a loop or abuse cannot burn quota.
6. `terraform destroy` for `dev` is documented in the runbook when not demoing.

## Things that silently cost money (watch out)
- DynamoDB tables created in the Console as on-demand by default → always provisioned via Terraform.
- Extra CloudWatch dashboards beyond 3, detailed monitoring, high-resolution custom metrics.
- Public IPv4 addresses (we have none).
- Orphaned resources after manual Console experiments: tag everything, delete experiments.
