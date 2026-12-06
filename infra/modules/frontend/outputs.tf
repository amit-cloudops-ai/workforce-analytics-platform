output "bucket_name" {
  description = "Private frontend bucket name; null until account-specific naming is implemented."
  value       = null
}

output "distribution_id" {
  description = "CloudFront distribution ID; null until the frontend resources are implemented."
  value       = null
}

output "domain_name" {
  description = "CloudFront distribution domain; null until the frontend resources are implemented."
  value       = null
}
