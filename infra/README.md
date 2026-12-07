# infra/

Terraform for all AWS application infrastructure. Never click-create resources that Terraform should own.

```
infra/
  bootstrap/        # one-time S3 state backend and GitHub OIDC bootstrap
  envs/dev|prod/    # isolated root modules, backends, providers and outputs
  modules/          # data, compute, auth, api, frontend, monitoring
  policies/         # reviewed GitHub OIDC and per-function IAM policy JSON
```

Rules: Terraform/provider versions are pinned; all resources receive Project/Env/ManagedBy tags; each Lambda has a dedicated least-privilege execution role; the shared Scheduler role is trusted only by EventBridge Scheduler in this account's default schedule group and can invoke only the two scheduled functions; DynamoDB is fixed at 11 RCU/WCU per environment; all public web access is through CloudFront OAC. Review a full plan for IAM scope, cost, replacement and destroy actions before any apply.
