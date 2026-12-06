output "frontend_bucket" {
  description = "Private S3 bucket used by the frontend deploy workflow."
  value       = module.frontend.bucket_name
}

output "cloudfront_distribution_id" {
  description = "CloudFront distribution ID used by the deploy invalidation step."
  value       = module.frontend.distribution_id
}

output "cloudfront_domain" {
  description = "CloudFront distribution domain name used to construct siteUrl."
  value       = module.frontend.domain_name
}

output "api_url" {
  description = "HTTPS API Gateway base URL used by frontend config.json."
  value       = module.api.url
}

output "cognito_user_pool_id" {
  description = "Cognito user pool ID used by smoke tests and runbooks."
  value       = module.auth.user_pool_id
}

output "cognito_client_id" {
  description = "Public Cognito app client ID used by frontend config.json."
  value       = module.auth.client_id
}

output "cognito_domain" {
  description = "Full Cognito Hosted UI base URL, including https://."
  value       = module.auth.domain
}

output "sns_alert_topic_arn" {
  description = "SNS topic ARN used by monitoring notifications."
  value       = module.monitoring.topic_arn
}
