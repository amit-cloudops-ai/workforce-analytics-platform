# module: monitoring

Creates the health-snapshot Lambda, 15-minute EventBridge Scheduler schedule, SNS alert topic and CloudWatch alarms.

The health-snapshot Lambda queries API Gateway and all five Lambda functions, then writes four TTL-backed health metrics to the analytics table. It reuses the compute module's tightly scoped Scheduler execution role; there is one role trusted only by the exact two project schedule ARNs.

Alarms cover missing aggregator success over 26 hours, Lambda errors for each function and API Gateway 5xx responses. An email subscription is created only when `alert_email` is explicitly supplied; the recipient must confirm the SNS subscription.

Inputs: common project/environment/region/tags, compute/API function-name maps, package directory, API ID/stage, scheduler role ARN and optional alert email.
Output: `topic_arn`.
