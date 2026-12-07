output "function_names" {
  description = "Stable names for the aggregator and health snapshot functions."
  value = {
    aggregator      = "wfa-${var.environment}-aggregator"
    health_snapshot = "wfa-${var.environment}-health-snapshot"
  }
}

output "scheduler_role_arn" {
  description = "Shared, source-ARN-scoped EventBridge Scheduler execution role."
  value       = aws_iam_role.scheduler_execution.arn
}
