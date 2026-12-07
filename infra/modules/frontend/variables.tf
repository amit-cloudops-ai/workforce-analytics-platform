variable "project" {
  description = "Project identifier used in resource names and tags."
  type        = string
}
variable "environment" {
  description = "Environment namespace, either dev or prod."
  type        = string
  validation {
    condition     = contains(["dev", "prod"], var.environment)
    error_message = "environment must be dev or prod."
  }
}
variable "region" {
  description = "AWS region for this environment."
  type        = string
}
variable "tags" {
  description = "Common project, environment and management tags."
  type        = map(string)
}
variable "api_url" {
  description = "API Gateway HTTPS base URL permitted by the frontend CSP."
  type        = string
  default     = null
}
variable "cognito_domain" {
  description = "Cognito Hosted UI origin permitted by the frontend CSP."
  type        = string
  default     = null
}
variable "site_url" {
  description = "Public HTTPS frontend URL reserved for a future custom domain."
  type        = string
  default     = null
}
