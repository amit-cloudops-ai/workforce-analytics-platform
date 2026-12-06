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
variable "callback_urls" {
  description = "Allowed Cognito Hosted UI callback URLs."
  type        = list(string)
  default     = []
}

variable "logout_urls" {
  description = "Allowed Cognito Hosted UI logout URLs."
  type        = list(string)
  default     = []
}
