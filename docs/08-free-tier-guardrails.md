# 08. Free-tier guardrails

> AWS pricing, Free Tier eligibility and account-plan terms change. **Before provisioning anything**, inspect the account's current plan, remaining credits, expiry date, region-specific service eligibility and usage quotas. Record the evidence and re-check before each deployment and monthly. Do not assume historical 12-month Free Tier terms or an always-free allowance applies.

## Cost objective

The project targets the lowest practical cost and aims for **$0 usage while verified account eligibility and service allowances permit**. This is not a guaranteed $0 bill. Service pricing, free allowances, account-plan restrictions, regional availability and usage can change.

A $1 AWS Budget is an alert threshold, **not a hard spending cap**. Budget notifications can arrive after usage has occurred. Do not treat them as a mechanism that prevents charges. Stop deployment and review the account if eligibility or expected spend is unclear.

## Intended services and controls

| Service | Intended usage | Required cost control |
|---|---|---|
| Lambda | Five small Python functions, arm64 | Verify current request and duration allowances; keep memory, timeout and invocation volume minimal |
| DynamoDB | Five tables, on-demand (PAY_PER_REQUEST) since the production-hardening sprint | Pay per request; no idle capacity cost and no throttling at 2 RCU. Previous design: 11 RCU / 11 WCU provisioned per env |
| API Gateway HTTP API | Six read-only routes | Verify current regional pricing and applicable allowance; enforce throttling |
| S3 | Static site and Terraform state buckets | Keep storage and requests minimal; block public access; verify storage and request pricing |
| CloudFront | One distribution | Verify current data-transfer and request allowances; use usage monitoring |
| Cognito | One user pool and a small test-user set | Verify current feature-tier pricing; paid security features are prohibited for v1 |
| EventBridge Scheduler | Two schedules | Verify current schedule pricing and allowance |
| CloudWatch | Logs, metrics and alarms | 14-day log retention; keep custom metrics and alarms within the design limits; verify ingestion and alarm pricing |
| SNS | Email alerts | Verify notification pricing and quotas |
| IAM, STS and Budgets | Identity and cost visibility | Verify current service limits and any applicable budget charges |

The table is an architecture allowlist, **not a claim that every listed service is free in every account or region**. Phase 8 must validate each service against the actual account before deployment.

## Prohibited by the v1 cost design

These resources and services are unconditionally prohibited by the v1 cost design: NAT Gateway, ALB/NLB, EC2/EBS, RDS/Aurora, WAF, Secrets Manager, customer-managed KMS keys, VPC endpoints, Lambda inside a VPC, DynamoDB on-demand mode, DynamoDB PITR/backups, DAX, X-Ray, Route 53 hosted zones, ACM Private CA, Cognito paid security features, additional CloudTrail trails, GuardDuty, Config, Inspector, Macie, Amplify Hosting, and any service outside the allowlist. No ADR or cost approval can authorize an exception to this list. A future scope change must first revise the repository's hard rules and approved architecture before implementation; until then, these services remain prohibited.

## Cost controls

1. Configure a $1 cost budget with actual and forecast notifications, plus a zero-spend budget if available in the account.
2. Treat budget notifications as alerts only; they do not stop resource usage or guarantee a spending ceiling.
3. Set 14-day log retention on every application log group.
4. Review Billing, Free Tier / credits, and Cost Explorer before deployment and monthly.
5. Run the health snapshot on its documented 15-minute schedule, not on every user request.
6. Enforce API throttling and avoid unbounded retries or high-frequency polling.
7. Keep dev resources destroyable and document the cleanup path before provisioning.
8. Tag all resources with Project, Env and ManagedBy so charges can be attributed.

## Common cost traps

- DynamoDB tables created manually outside Terraform.
- Excessive CloudWatch log ingestion, custom metrics, dashboards or high-resolution metrics.
- CloudFront data transfer or request volume beyond the current allowance.
- Public IPv4 addresses, NAT Gateways and other continuously billed networking resources.
- Orphaned resources left by console experiments or failed deployments.
- Cognito feature-tier upgrades or paid security features, which are prohibited for v1.
