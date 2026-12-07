# health_snapshot (Workstream A)

The scheduled Lambda makes one batched CloudWatch `GetMetricData` request for the previous 60 minutes. It sums API Gateway HTTP API `Count`/`5xx` and Lambda `Errors`/`Invocations` for the configured function set, then writes four `sys_*` rows to the analytics table. Each row uses a UTC minute key and a seven-day TTL.

Required environment:
- `ANALYTICS_TABLE`: environment-specific analytics DynamoDB table.
- `API_ID` and `API_STAGE`: HTTP API dimensions (the stage is normally `$default`).
- `LAMBDA_FUNCTION_NAMES`: comma-separated names for the aggregator, health snapshot and three API Lambdas.

The handler validates its dimensions before making the CloudWatch call. It does not call CloudWatch from dashboard requests; `/system/health` continues to read only DynamoDB, per ADR-0006 and WFA-025.
