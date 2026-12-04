# Stable root-output contract from docs/02-architecture.md.
# Values remain null until the corresponding resource modules are implemented.

output "frontend_bucket" {
  description = "Private S3 bucket for the frontend."
  value       = null
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID for frontend invalidations."
  value       = null
}

output "cloudfront_domain" {
  description = "CloudFront distribution hostname."
  value       = null
}

output "api_url" {
  description = "HTTP API base URL."
  value       = null
}

output "cognito_user_pool_id" {
  description = "Cognito user pool ID."
  value       = null
}

output "cognito_client_id" {
  description = "Cognito app client ID."
  value       = null
}

output "cognito_domain" {
  description = "Full Cognito hosted UI base URL."
  value       = null
}

output "sns_alert_topic_arn" {
  description = "SNS alert topic ARN."
  value       = null
}
