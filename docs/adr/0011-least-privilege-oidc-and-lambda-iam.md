# ADR-0011: Least-privilege GitHub OIDC and Lambda IAM policies

- Status: Proposed for review before WFA-002
- Date: 2026-12-06
- Decider: Project lead

## Context

The original OIDC bootstrap note used AdministratorAccess for the deployment roles as temporary technical debt. WFA-035 must replace that design before the AWS account/OIDC bootstrap. The application is a single-region serverless workload in `ap-south-1`, with separate dev/prod name prefixes and separate Terraform state keys. The current repository contains Terraform provider/backend skeletons and module interface notes; the concrete resource modules are not yet implemented.

## Decision

Use three custom GitHub OIDC permission policies:

- `github-oidc-plan.json`: read-only metadata access to dev resources and dev Terraform state. S3 lockfile operations are the sole write exception, restricted to the exact `dev/terraform.tfstate.tflock` object because the S3 backend's native lock requires GetObject, PutObject and DeleteObject. The plan role cannot write the state object or application resources.
- `github-oidc-dev.json`: state and lockfile access for dev plus lifecycle actions on WFA-prefixed dev resources.
- `github-oidc-prod.json`: equivalent lifecycle actions scoped to WFA-prefixed prod resources and the prod state key.

The account component of resource ARNs uses the IAM policy variable `${aws:PrincipalAccount}`; Lambda execution-role policies use `${aws:PrincipalTag/Env}`. Each Lambda role must carry `Project=workforce-analytics-platform` and `Env=dev|prod` tags.

Use one execution policy per Lambda function. The aggregator reads the source tables and writes analytics/attrition-risk tables; the health snapshot writes analytics and reads CloudWatch metrics; the API functions receive only the DynamoDB read actions required by their route. Every function writes logs only to its own log group.

EventBridge Scheduler requires a distinct target execution role. It is named `wfa-<env>-scheduler-execution-role`, trusted by `scheduler.amazonaws.com`, and can invoke only the aggregator and health-snapshot functions. Its PassRole statement is separate from the five Lambda execution-role PassRole statement.

CloudFront distribution creation is limited by Project/Env request tags. Create permissions for Origin Access Controls, cache policies and response-headers policies are intentionally deferred until WFA-032 defines the tagging/ownership contract for those global resources. The policy set is therefore not a claim that the future frontend Terraform module can deploy without a reviewed follow-up permission change.\n\n## IAM PassRole boundaries

- The Lambda PassRole statement lists exactly the five named function execution-role ARNs and requires `iam:PassedToService=lambda.amazonaws.com`.
- The Scheduler PassRole statement lists exactly one scheduler execution-role ARN and requires `iam:PassedToService=scheduler.amazonaws.com`.
- No wildcard role ARN and no `iam:PassRole` permission is present in the plan policy.

## Resource wildcard exceptions

The following action-only exceptions are intentional:

| Statement | Action(s) | Reason and restriction |
|---|---|---|
| `CallerIdentity` | `sts:GetCallerIdentity` | STS action does not support resource-level permissions; no other STS actions are granted |
| `CloudWatchReadMetadata` | `cloudwatch:DescribeAlarms`, `cloudwatch:ListMetrics` | Account/region metadata APIs; limited to `ap-south-1` |
| `ReadCloudWatchMetrics` | `cloudwatch:GetMetricData` | CloudWatch metric query API; limited to `ap-south-1` and the tagged Lambda principal |
| `CognitoCreatePool` | `cognito-idp:CreateUserPool` | Create-time resource ID is not known; constrained by region and Project/Env request tags |
| `CloudFrontCreateDistribution` | `cloudfront:CreateDistribution` | Create-time distribution ID is not known; constrained by Project/Env request tags |

All other resource wildcards are anchored to WFA environment/function prefixes or exact named role ARNs.

## Trust relationship

The trust policies are created manually only in WFA-002, after Phase 7 approval. Use exact audience `sts.amazonaws.com` and exact subject claims:

- dev: `repo:amit-cloudops-ai/workforce-analytics-platform:environment:dev`
- prod: `repo:amit-cloudops-ai/workforce-analytics-platform:environment:prod`
- plan: `repo:amit-cloudops-ai/workforce-analytics-platform:pull_request`

No wildcard subject claim is allowed.

## Validation and operational boundary

Static tests validate policy JSON, allowed service namespaces, state-key isolation, PassRole exact names, wildcard exceptions, and Lambda permission boundaries. Checkov scans Terraform IaC in CI; Gitleaks scans repository history. Terraform validation uses `init -backend=false` and requires no AWS credentials. No AWS role, policy, state bucket, provider, application resource or remote state is created by WFA-035.

Because the Terraform resource modules are not yet present, this policy set is a reviewed baseline rather than proof that a future plan will succeed without further action. Before WFA-002, reconcile each final module's provider actions with these documents; add only narrowly justified permissions in a reviewed change. Do not broaden to AdministratorAccess or AWS-managed ReadOnlyAccess.
