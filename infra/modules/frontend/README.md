# module: frontend

Creates a private, account-unique S3 bucket and a CloudFront distribution using Origin Access Control (OAC). S3 blocks all public access, enforces bucket-owner ownership and AES-256 server-side encryption. The bucket policy permits reads only from this distribution.

CloudFront uses HTTPS-only viewer connections, the AWS-managed CachingOptimized cache policy, SPA fallback for 403/404, and a custom response headers policy with CSP, HSTS, frame denial, MIME sniffing protection and referrer policy.

Inputs: common project/environment/region/tags, API URL, Cognito Hosted UI domain and optional future custom site URL.
Outputs: `bucket_name`, `distribution_id` and `domain_name`.
