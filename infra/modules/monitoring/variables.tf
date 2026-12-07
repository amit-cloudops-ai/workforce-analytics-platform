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
  description = "Stable aggregator and health snapshot function names."
  type        = map(string)
}
variable "api_function_names" {
  description = "Names of the three API Lambda functions."
  type        = map(string)
}
variable "package_dir" {
  description = "Directory containing packaged Lambda ZIPs."
  type        = string
}
variable "api_id" {
  description = "API Gateway HTTP API ID used by the health snapshot and 5xx alarm."
  type        = string
}
variable "api_stage" {
  description = "API Gateway stage name used by CloudWatch metrics."
  type        = string
}
variable "scheduler_role_arn" {
  description = "Shared Scheduler execution role created by the compute module."
  type        = string
}
variable "alert_email" {
  description = "Optional email target for SNS alarm notifications."
  type        = string
  default     = null
}
