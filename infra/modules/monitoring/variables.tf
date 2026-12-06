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
variable "compute_function_names" {
  description = "Planned aggregator and health snapshot function names."
  type        = map(string)
}

variable "api_function_names" {
  description = "Planned API Lambda function names."
  type        = map(string)
}

variable "alert_email" {
  description = "Optional email target for SNS alarm notifications."
  type        = string
  default     = null
}
