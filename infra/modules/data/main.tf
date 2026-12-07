resource "aws_dynamodb_table" "employees" {
  name           = "wfa-${var.environment}-employees"
  billing_mode   = "PROVISIONED"
  hash_key       = "employee_id"
  read_capacity  = 5
  write_capacity = 5

  attribute {
    name = "employee_id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = false
  }

  tags = var.tags
}

resource "aws_dynamodb_table" "leave_records" {
  name           = "wfa-${var.environment}-leave-records"
  billing_mode   = "PROVISIONED"
  hash_key       = "employee_id"
  range_key      = "leave_start"
  read_capacity  = 5
  write_capacity = 5

  attribute {
    name = "employee_id"
    type = "S"
  }

  attribute {
    name = "leave_start"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = false
  }

  tags = var.tags
}

resource "aws_dynamodb_table" "recruitment_events" {
  name           = "wfa-${var.environment}-recruitment-events"
  billing_mode   = "PROVISIONED"
  hash_key       = "month"
  range_key      = "candidate_id"
  read_capacity  = 4
  write_capacity = 4

  attribute {
    name = "month"
    type = "S"
  }

  attribute {
    name = "candidate_id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = false
  }

  tags = var.tags
}

resource "aws_dynamodb_table" "analytics" {
  name           = "wfa-${var.environment}-analytics"
  billing_mode   = "PROVISIONED"
  hash_key       = "metric_name"
  range_key      = "date"
  read_capacity  = 6
  write_capacity = 6

  attribute {
    name = "metric_name"
    type = "S"
  }

  attribute {
    name = "date"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = false
  }

  ttl {
    attribute_name = "ttl"
    enabled        = true
  }

  tags = var.tags
}

resource "aws_dynamodb_table" "attrition_risk" {
  name           = "wfa-${var.environment}-attrition-risk"
  billing_mode   = "PROVISIONED"
  hash_key       = "period"
  range_key      = "employee_id"
  read_capacity  = 3
  write_capacity = 3

  attribute {
    name = "period"
    type = "S"
  }

  attribute {
    name = "employee_id"
    type = "S"
  }

  server_side_encryption {
    enabled = true
  }

  point_in_time_recovery {
    enabled = false
  }

  tags = var.tags
}
