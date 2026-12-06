output "table_names" {
  description = "Stable table naming contract; no DynamoDB tables are created by this interface-only module."
  value = {
    employees          = "wfa-${var.environment}-employees"
    leave_records      = "wfa-${var.environment}-leave-records"
    recruitment_events = "wfa-${var.environment}-recruitment-events"
    analytics          = "wfa-${var.environment}-analytics"
    attrition_risk     = "wfa-${var.environment}-attrition-risk"
  }
}
