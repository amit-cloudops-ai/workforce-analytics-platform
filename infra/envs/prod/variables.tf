variable "project" {
  description = "Stable project identifier used for names and resource tags."
  type        = string
  default     = "workforce-analytics-platform"
}

variable "environment" {
  description = "Isolated deployment environment."
  type        = string
  default     = "prod"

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
  description = "Cognito Hosted UI callback URLs supplied when auth infrastructure is implemented."
  type        = list(string)
  default     = []
}

variable "auth_logout_urls" {
  description = "Cognito Hosted UI logout URLs supplied when auth infrastructure is implemented."
  type        = list(string)
  default     = []
}

variable "site_url" {
  description = "Public HTTPS site URL; null until the frontend module is implemented."
  type        = string
  default     = null
}

variable "alert_email" {
  description = "Optional SNS email subscription target; null until monitoring is implemented."
  type        = string
  default     = null
}
