# IAM policy set

This directory contains customer-managed permission-policy documents for the Workforce Analytics platform. These are not attached to AWS roles by this change. WFA-002 remains the only point at which the owner may create the OIDC provider/roles and attach the reviewed policies, after Phase 7 approval and account/cost readiness.

## OIDC roles

| Role | Policy | State access | Application permissions |
|---|---|---|---|
| `wfa-github-plan` | `github-oidc-plan.json` | dev state read; dev lockfile read/write/delete | read-only metadata; no application writes |
| `wfa-github-deploy-dev` | `github-oidc-dev.json` | dev state + lockfile | dev resources only |
| `wfa-github-deploy-prod` | `github-oidc-prod.json` | prod state + lockfile | prod resources only |

The plan workflow currently plans only `infra/envs/dev`, so the plan role cannot access the prod state key. Native S3 lockfile operations require PutObject and DeleteObject on the exact `*.tflock` object; those permissions do not grant writes to the Terraform state object or application resources.

The account ID is represented by the literal `__ACCOUNT_ID__` in account-scoped policy ARNs. The Phase 8 bootstrap substitutes the authenticated caller's account ID at runtime before creating or updating managed policies. No account identifier is committed to source control.

## Lambda execution policies

Each Lambda function has its own policy document. Execution roles must carry `Project=workforce-analytics-platform` and `Env=dev|prod` principal tags. Resource ARNs use `${aws:PrincipalTag/Env}` so a dev function cannot address prod tables or log groups. Role names are fixed as `wfa-<env>-<function>-execution-role`.

| Policy | DynamoDB | CloudWatch |
|---|---|---|
| `lambda-aggregator.json` | read employees, leave_records, recruitment_events; write analytics and attrition_risk | EMF via logs only |
| `lambda-health-snapshot.json` | write analytics | GetMetricData only |
| `lambda-api-metrics.json` | query analytics | — |
| `lambda-api-attrition.json` | query attrition_risk and analytics | — |
| `lambda-api-org.json` | scan employees | — |
| `scheduler-execution.json` | invoke only the aggregator and health-snapshot Lambdas | — |

All Lambda policies grant only CreateLogStream and PutLogEvents on their own named log group. The deploy roles can create/manage only WFA-prefixed Lambda log groups and the single `/aws/apigateway/wfa-<env>-api` access-log group per environment. The plan role can describe only those same two path families. The separate `wfa-<env>-scheduler-execution-role` is passed only to `scheduler.amazonaws.com` and can invoke only the aggregator and health-snapshot functions. It is not a Lambda execution role and is intentionally kept in its own policy. No function policy grants broad DynamoDB, IAM, S3, Secrets Manager, KMS or network permissions.

## Deliberately narrow wildcard cases

- `sts:GetCallerIdentity` uses Resource `*` because STS does not support resource-level scoping for this action; no other STS action is granted.
- CloudWatch `DescribeAlarms` / `ListMetrics` and the health-snapshot `GetMetricData` use Resource `*` because the APIs do not support resource-level authorization; each is restricted to `ap-south-1` and (for Lambda) the expected principal tags.
- Cognito `CreateUserPool` and CloudFront `CreateDistribution` use Resource `*` for creation-time authorization; both require the project/environment request tags, and Cognito is region restricted.
- CloudFront `CreateOriginAccessControl` and `CreateResponseHeadersPolicy` use Resource `*` because the AWS service authorization reference does not expose resource-level scoping or create-time condition keys for those actions. These are the only two additional unconditioned CloudFront create actions. Their read/update/delete lifecycle actions are scoped to the exact account's OAC and response-headers-policy ARN types. Neither resource supports the WFA Project/Env tag condition used for distributions.
- Every other wildcard in a resource ARN is scoped to the WFA environment/function naming convention. IAM PassRole is split into two exact-name statements: the five Lambda execution roles require `iam:PassedToService=lambda.amazonaws.com`; the single scheduler execution role requires `iam:PassedToService=scheduler.amazonaws.com`.

CloudFront distribution creation is condition-scoped by Project/Env request tags. The WFA-032 frontend module creates one OAC and one response-headers policy per environment. Their two create actions cannot be condition-scoped by AWS IAM; they are therefore explicit unconditioned exceptions, with all subsequent lifecycle actions limited to the corresponding account-scoped ARN type. The module does not create custom cache policies; it references the AWS-managed CachingOptimized policy.

## Name-scoped statements without tag conditions

These are limited by resource name or path only, because a tag condition would deny the request:

- EventBridge schedules cannot be tagged.
- DynamoDB table lifecycle (reads already required an unconditioned statement in practice).
- SNS subscription reads and unsubscribe.
- HTTP API child resources (`/apis/*/*`): routes, integrations, authorizer and stage are not documented to inherit the API's tags. API IDs are random, so this statement cannot separate dev from prod or from other HTTP APIs in the account. Creating, changing and deleting the API itself still requires the Project/Env tags.

`logs:*LogDelivery`, the log resource policy actions and `cognito-idp:DescribeUserPoolDomain` do not support resource-level scoping and are limited to `ap-south-1`.

After changing a policy file, re-run `infra/bootstrap/phase8-bootstrap.sh`; merging alone does not update the live roles.
