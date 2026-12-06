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
variable "table_names" {
  description = "Planned DynamoDB table names from the data module."
  type        = map(string)
}

variable "compute_function_names" {
  description = "Planned shared compute function names."
  type        = map(string)
}

variable "user_pool_id" {
  description = "Cognito user pool ID; null until the auth module creates it."
  type        = string
  default     = null
}
