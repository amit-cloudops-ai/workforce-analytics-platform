output "bucket_name" {
  description = "Private S3 bucket used by the frontend deploy workflow."
  value       = aws_s3_bucket.frontend.id
}
output "distribution_id" {
  description = "CloudFront distribution ID used by the deploy invalidation step."
  value       = aws_cloudfront_distribution.frontend.id
}
output "domain_name" {
  description = "CloudFront distribution domain name."
  value       = aws_cloudfront_distribution.frontend.domain_name
}
