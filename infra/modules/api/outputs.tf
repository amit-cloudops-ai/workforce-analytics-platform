output "url" {
  description = "API Gateway HTTPS base URL; null until the API resources are implemented."
  value       = null
}

output "function_names" {
  description = "Stable API Lambda naming contract; no functions are created by this interface-only module."
  value = {
    api_metrics   = "wfa-${var.environment}-api-metrics"
    api_attrition = "wfa-${var.environment}-api-attrition"
    api_org       = "wfa-${var.environment}-api-org"
  }
}
