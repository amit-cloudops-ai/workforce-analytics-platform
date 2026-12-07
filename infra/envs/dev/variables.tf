variable "project" {
  description = "Stable project identifier used for names and resource tags."
  type        = string
  default     = "workforce-analytics-platform"
}

variable "environment" {
  description = "Isolated deployment environment."
  type        = string
  default     = "dev"
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}

variable "region" {
  description = "Single supported AWS region for this project."
  type        = string
  default     = "ap-south-1"
  validation {
    condition     = var.region == "ap-south-1"
    error_message = "This project is currently restricted to ap-south-1."
  }
}

variable "lambda_package_dir" {
  description = "Repository-relative location of packaged Lambda zip files."
  type        = string
  default     = "../../../build"
}

variable "auth_callback_urls" {
  description = "Cognito Hosted UI callback URLs; add the CloudFront URL after the first infrastructure plan."
  type        = list(string)
  default     = ["http://localhost:8080"]
}

variable "auth_logout_urls" {
  description = "Cognito Hosted UI logout URLs; add the CloudFront URL after the first infrastructure plan."
  type        = list(string)
  default     = ["http://localhost:8080"]
}

variable "api_cors_origins" {
  description = "Explicit browser origins allowed by API Gateway; add the CloudFront URL after the first infrastructure plan."
  type        = list(string)
  default     = ["http://localhost:8080"]
}

variable "site_url" {
  description = "Optional public HTTPS custom site URL; CloudFront default domain is used when null."
  type        = string
  default     = null
}

variable "alert_email" {
  description = "Optional SNS email subscription target for application alarms."
  type        = string
  default     = null
}
