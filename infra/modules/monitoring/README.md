# module: monitoring

Terraform resources for scheduled health snapshots and the later alarm/SNS work.

## Existing module contract
Inputs remain the common project/environment/region/tags, compute/API function-name maps and optional `alert_email`. The existing `topic_arn` output remains null until WFA-034 creates the SNS alert topic. Do not remove or rename that contract.

## WFA-025: health snapshot schedule
WFA-025 creates the 15-minute EventBridge Scheduler schedule and a dedicated execution role. The role trusts only EventBridge Scheduler for the exact schedule ARN and can invoke only `wfa-<env>-health-snapshot`. The target Lambda name comes from the compute module's stable `compute_function_names.health_snapshot` contract.

## WFA-034: alarms and notifications
WFA-034 owns the SNS alert topic, CloudWatch alarms and notification subscription. Those resources are intentionally not included in this WFA-025 change.
