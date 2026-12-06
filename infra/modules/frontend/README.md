# module: frontend

Terraform interface for the private S3 bucket, CloudFront distribution, OAC
and response security headers. Resource implementation is WFA-032.

Inputs: common project/environment/region/tags, `api_url`, `site_url`.
Outputs: `bucket_name`, `distribution_id`, and `domain_name`.

Resource-derived outputs remain null until WFA-032 determines the account-safe
bucket name and creates the frontend resources. This WFA-003 interface module
creates no AWS resources.
