output "function_names" {
  description = "Stable shared compute Lambda naming contract; no functions are created by this interface-only module."
  value = {
    aggregator      = "wfa-${var.environment}-aggregator"
    health_snapshot = "wfa-${var.environment}-health-snapshot"
  }
}
