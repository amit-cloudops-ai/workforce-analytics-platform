# module: api

Creates three least-privilege Python 3.12 ARM64 Lambda functions and an API Gateway HTTP API with a Cognito JWT authorizer, six GET routes, explicit CORS origins, throttling and structured access logs.

Routes:
- `GET /metrics/headcount`
- `GET /metrics/leave`
- `GET /metrics/funnel`
- `GET /attrition/top10`
- `GET /org/tree`
- `GET /system/health`

All routes require a valid Cognito JWT. The handlers additionally enforce membership in `HR_Admin` or `Leadership`.

Inputs: common project/environment/region/tags, `table_names`, `package_dir`, Cognito pool/client IDs and explicit `cors_origins`.
Outputs: API `url`, `api_id`, `stage_name` and the three API Lambda names.
