resource "aws_dynamodb_table" "employees" {
  #checkov:skip=CKV_AWS_28:docs/08 prohibits DynamoDB PITR and backups in the v1 cost design.
  #checkov:skip=CKV_AWS_119:docs/08 requires AWS-owned-key encryption; customer-managed KMS keys are prohibited for v1.
  #checkov:skip=CKV2_AWS_16:On-demand (PAY_PER_REQUEST) scales automatically; autoscaling policies do not apply.
  name         = "wfa-${var.environment}-employees"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "employee_id"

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
  #checkov:skip=CKV_AWS_28:docs/08 prohibits DynamoDB PITR and backups in the v1 cost design.
  #checkov:skip=CKV_AWS_119:docs/08 requires AWS-owned-key encryption; customer-managed KMS keys are prohibited for v1.
  #checkov:skip=CKV2_AWS_16:On-demand (PAY_PER_REQUEST) scales automatically; autoscaling policies do not apply.
  name         = "wfa-${var.environment}-leave-records"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "employee_id"
  range_key    = "leave_start"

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
  #checkov:skip=CKV_AWS_28:docs/08 prohibits DynamoDB PITR and backups in the v1 cost design.
  #checkov:skip=CKV_AWS_119:docs/08 requires AWS-owned-key encryption; customer-managed KMS keys are prohibited for v1.
  #checkov:skip=CKV2_AWS_16:On-demand (PAY_PER_REQUEST) scales automatically; autoscaling policies do not apply.
  name         = "wfa-${var.environment}-recruitment-events"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "month"
  range_key    = "candidate_id"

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
  #checkov:skip=CKV_AWS_28:docs/08 prohibits DynamoDB PITR and backups in the v1 cost design.
  #checkov:skip=CKV_AWS_119:docs/08 requires AWS-owned-key encryption; customer-managed KMS keys are prohibited for v1.
  #checkov:skip=CKV2_AWS_16:On-demand (PAY_PER_REQUEST) scales automatically; autoscaling policies do not apply.
  name         = "wfa-${var.environment}-analytics"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "metric_name"
  range_key    = "date"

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
  #checkov:skip=CKV_AWS_28:docs/08 prohibits DynamoDB PITR and backups in the v1 cost design.
  #checkov:skip=CKV_AWS_119:docs/08 requires AWS-owned-key encryption; customer-managed KMS keys are prohibited for v1.
  #checkov:skip=CKV2_AWS_16:On-demand (PAY_PER_REQUEST) scales automatically; autoscaling policies do not apply.
  name         = "wfa-${var.environment}-attrition-risk"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "period"
  range_key    = "employee_id"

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
