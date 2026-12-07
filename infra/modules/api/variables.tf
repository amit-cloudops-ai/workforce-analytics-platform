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
  description = "DynamoDB table names from the data module."
  type        = map(string)
}

variable "package_dir" {
  description = "Directory containing packaged Lambda ZIPs."
  type        = string
}

variable "user_pool_id" {
  description = "Cognito user pool ID used as the JWT issuer."
  type        = string
}

variable "user_pool_client_id" {
  description = "Public Cognito SPA app client ID used as the JWT audience."
  type        = string
}

variable "cors_origins" {
  description = "Explicit browser origins permitted by the HTTP API."
  type        = list(string)
  default     = []
}
