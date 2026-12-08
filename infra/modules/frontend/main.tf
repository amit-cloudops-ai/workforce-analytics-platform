data "aws_caller_identity" "current" {}

locals {
  bucket_name = "wfa-${var.environment}-${data.aws_caller_identity.current.account_id}-frontend"
  origin_id   = "wfa-${var.environment}-private-spa"
  api_origin  = var.api_url == null ? "" : trimsuffix(var.api_url, "/")
  auth_origin = var.cognito_domain == null ? "" : trimsuffix(var.cognito_domain, "/")
  content_security_policy = join(" ", [
    "default-src 'self';",
    "base-uri 'self';",
    "object-src 'none';",
    "frame-ancestors 'none';",
    "script-src 'self' https://cdn.jsdelivr.net;",
    "style-src 'self' https://fonts.googleapis.com;",
    "font-src 'self' https://fonts.gstatic.com;",
    "img-src 'self' data:;",
    "connect-src 'self' ${local.api_origin} ${local.auth_origin};",
    "form-action 'self' ${local.auth_origin};"
  ])
}

resource "aws_s3_bucket" "frontend" {
  #checkov:skip=CKV_AWS_144:Cross-region replication is excluded by the approved single-region Mumbai design and would add storage/transfer cost.
  #checkov:skip=CKV_AWS_145:Static frontend assets use SSE-S3; customer-managed KMS encryption is not required for public build artifacts.
  #checkov:skip=CKV_AWS_18:Direct public bucket access is blocked; CloudFront access logs are intentionally disabled to avoid a second log bucket and recurring storage cost.
  #checkov:skip=CKV2_AWS_62:This bucket contains only static build assets deployed by GitHub Actions; no S3 event consumer exists.
  bucket = local.bucket_name
  tags   = var.tags
}

resource "aws_s3_bucket_versioning" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_lifecycle_configuration" "frontend" {
  bucket     = aws_s3_bucket.frontend.id
  depends_on = [aws_s3_bucket_versioning.frontend]

  rule {
    id     = "expire-old-frontend-versions"
    status = "Enabled"

    filter {}

    noncurrent_version_expiration {
      noncurrent_days           = 30
      newer_noncurrent_versions = 2
    }

    abort_incomplete_multipart_upload {
      days_after_initiation = 7
    }
  }
}

resource "aws_s3_bucket_public_access_block" "frontend" {
  bucket                  = aws_s3_bucket.frontend.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "frontend" {
  bucket = aws_s3_bucket.frontend.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_cloudfront_origin_access_control" "frontend" {
  name                              = "wfa-${var.environment}-frontend-oac"
  description                       = "Read-only access to the private Workforce Analytics SPA bucket."
  origin_access_control_origin_type = "s3"
  signing_behavior                  = "always"
  signing_protocol                  = "sigv4"
}

resource "aws_cloudfront_response_headers_policy" "security" {
  name = "wfa-${var.environment}-security-headers"

  security_headers_config {
    content_security_policy {
      content_security_policy = local.content_security_policy
      override                = true
    }

    content_type_options {
      override = true
    }

    frame_options {
      frame_option = "DENY"
      override     = true
    }

    referrer_policy {
      referrer_policy = "strict-origin-when-cross-origin"
      override        = true
    }

    strict_transport_security {
      access_control_max_age_sec = 31536000
      include_subdomains         = true
      preload                    = true
      override                   = true
    }
  }
}

resource "aws_cloudfront_distribution" "frontend" {
  #checkov:skip=CKV_AWS_310:Static SPA has one private S3 origin; a failover origin would duplicate assets and increase cost without improving the v1 failure domain.
  #checkov:skip=CKV_AWS_86:CloudFront access logs require additional storage; API access logs and CloudWatch metrics provide the approved v1 telemetry.
  #checkov:skip=CKV_AWS_174:The default CloudFront certificate fixes the minimum protocol at TLSv1; a stricter policy needs a custom domain, which this project does not have.
  #checkov:skip=CKV_AWS_68:WAF is not included in the approved low-cost v1 architecture; authenticated API access and throttling are enabled.
  #checkov:skip=CKV_AWS_374:Global access is retained; authentication is enforced by Cognito rather than IP geolocation.
  #checkov:skip=CKV2_AWS_42:No custom domain is configured; the default CloudFront certificate is used.
  #checkov:skip=CKV2_AWS_47:No WAF WebACL is configured in v1; adding WAF and managed rules would introduce recurring cost.
  enabled             = true
  comment             = "Workforce Analytics ${var.environment} SPA"
  default_root_object = "index.html"
  price_class         = "PriceClass_100"
  tags                = var.tags

  origin {
    domain_name              = aws_s3_bucket.frontend.bucket_regional_domain_name
    origin_id                = local.origin_id
    origin_access_control_id = aws_cloudfront_origin_access_control.frontend.id
  }

  default_cache_behavior {
    target_origin_id           = local.origin_id
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD", "OPTIONS"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = "658327ea-f89d-4fab-a63d-7e88639e58f6"
    response_headers_policy_id = aws_cloudfront_response_headers_policy.security.id
  }

  custom_error_response {
    error_code            = 403
    response_code         = 200
    response_page_path    = "/index.html"
    error_caching_min_ttl = 0
  }

  custom_error_response {
    error_code            = 404
    response_code         = 200
    response_page_path    = "/index.html"
    error_caching_min_ttl = 0
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  viewer_certificate {
    cloudfront_default_certificate = true
    # AWS forces TLSv1 with the default certificate; any other value is permanent drift.
    minimum_protocol_version = "TLSv1"
  }

  depends_on = [
    aws_s3_bucket_public_access_block.frontend,
    aws_s3_bucket_ownership_controls.frontend,
    aws_s3_bucket_server_side_encryption_configuration.frontend,
    aws_s3_bucket_versioning.frontend,
    aws_s3_bucket_lifecycle_configuration.frontend
  ]
}

data "aws_iam_policy_document" "cloudfront_read" {
  statement {
    sid       = "AllowOnlyThisCloudFrontDistribution"
    effect    = "Allow"
    actions   = ["s3:GetObject"]
    resources = ["${aws_s3_bucket.frontend.arn}/*"]

    principals {
      type        = "Service"
      identifiers = ["cloudfront.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "AWS:SourceArn"
      values   = [aws_cloudfront_distribution.frontend.arn]
    }
  }
}

resource "aws_s3_bucket_policy" "frontend" {
  bucket = aws_s3_bucket.frontend.id
  policy = data.aws_iam_policy_document.cloudfront_read.json
}
