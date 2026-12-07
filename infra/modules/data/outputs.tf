output "table_names" {
  description = "Stable table naming contract for all five provisioned DynamoDB tables."
  value = {
    employees          = aws_dynamodb_table.employees.name
    leave_records      = aws_dynamodb_table.leave_records.name
    recruitment_events = aws_dynamodb_table.recruitment_events.name
    analytics          = aws_dynamodb_table.analytics.name
    attrition_risk     = aws_dynamodb_table.attrition_risk.name
  }
}
