# module: monitoring

Terraform interface for the SNS alarm topic, CloudWatch alarms and monitoring
subscriptions. Resource implementation is WFA-025/WFA-034.

Inputs: common project/environment/region/tags, compute/API function-name maps
and optional `alert_email`. Output: `topic_arn`.

The topic ARN remains null until monitoring resources are implemented. This
WFA-003 interface module creates no AWS resources.
