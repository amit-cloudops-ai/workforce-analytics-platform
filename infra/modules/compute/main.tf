data "aws_caller_identity" "current" {}

locals {
  aggregator_name      = "wfa-${var.environment}-aggregator"
  health_snapshot_name = "wfa-${var.environment}-health-snapshot"
  aggregator_schedule  = "wfa-${var.environment}-aggregator"
  health_schedule      = "wfa-${var.environment}-health-snapshot"
  schedule_arns = [
    "arn:aws:scheduler:${var.region}:${data.aws_caller_identity.current.account_id}:schedule/default/${local.aggregator_schedule}",
    "arn:aws:scheduler:${var.region}:${data.aws_caller_identity.current.account_id}:schedule/default/${local.health_schedule}",
  ]
  aggregator_policy = replace(
    file("${path.module}/../../policies/lambda-aggregator.json"),
    "__ACCOUNT_ID__",
    data.aws_caller_identity.current.account_id
  )
  scheduler_policy = replace(
    file("${path.module}/../../policies/scheduler-execution.json"),
    "__ACCOUNT_ID__",
    data.aws_caller_identity.current.account_id
  )
}

data "aws_iam_policy_document" "lambda_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "aggregator" {
  name               = "wfa-${var.environment}-aggregator-execution-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = var.tags
}

resource "aws_iam_role_policy" "aggregator" {
  name   = "aggregator-runtime"
  role   = aws_iam_role.aggregator.id
  policy = local.aggregator_policy
}

resource "aws_cloudwatch_log_group" "aggregator" {
  #checkov:skip=CKV_AWS_158:CloudWatch Logs uses AWS-owned encryption at rest; no customer records are logged and a CMK adds cost.
  #checkov:skip=CKV_AWS_338:14-day retention is the approved low-cost operational window; application records remain in DynamoDB.
  name              = "/aws/lambda/${local.aggregator_name}"
  retention_in_days = 14
  tags              = var.tags
}

resource "aws_lambda_function" "aggregator" {
  #checkov:skip=CKV_AWS_50:X-Ray tracing is deferred; structured logs and CloudWatch metrics provide v1 observability without tracing charges.
  #checkov:skip=CKV_AWS_173:Only non-secret resource names are environment variables; Lambda encrypts environment data at rest with an AWS-owned key.
  #checkov:skip=CKV_AWS_117:Function calls public AWS service endpoints only; VPC/NAT would add recurring cost without private resources.
  #checkov:skip=CKV_AWS_116:This function is invoked asynchronously by EventBridge Scheduler with bounded retries; Scheduler owns invocation retry semantics.
  #checkov:skip=CKV_AWS_272:Code signing is deferred; CI packages the function from reviewed repository source and pinned build dependencies.
  function_name                  = local.aggregator_name
  description                    = "Daily idempotent workforce analytics aggregation."
  role                           = aws_iam_role.aggregator.arn
  runtime                        = "python3.12"
  handler                        = "handler.lambda_handler"
  architectures                  = ["arm64"]
  memory_size                    = 512
  timeout                        = 120
  reserved_concurrent_executions = 1
  filename                       = "${var.package_dir}/aggregator.zip"
  source_code_hash               = filebase64sha256("${var.package_dir}/aggregator.zip")

  environment {
    variables = {
      EMPLOYEES_TABLE          = var.table_names.employees
      LEAVE_RECORDS_TABLE      = var.table_names.leave_records
      RECRUITMENT_EVENTS_TABLE = var.table_names.recruitment_events
      ANALYTICS_TABLE          = var.table_names.analytics
      ATTRITION_RISK_TABLE     = var.table_names.attrition_risk
    }
  }

  tags       = var.tags
  depends_on = [aws_cloudwatch_log_group.aggregator, aws_iam_role_policy.aggregator]
}

data "aws_iam_policy_document" "scheduler_assume_role" {
  statement {
    sid     = "AllowOnlyProjectSchedules"
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["scheduler.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }

    condition {
      test     = "ArnEquals"
      variable = "aws:SourceArn"
      values   = local.schedule_arns
    }
  }
}

resource "aws_iam_role" "scheduler_execution" {
  name               = "wfa-${var.environment}-scheduler-execution-role"
  assume_role_policy = data.aws_iam_policy_document.scheduler_assume_role.json
  tags               = var.tags
}

resource "aws_iam_role_policy" "scheduler_execution" {
  name   = "invoke-project-scheduled-lambdas"
  role   = aws_iam_role.scheduler_execution.id
  policy = local.scheduler_policy
}

resource "aws_scheduler_schedule" "aggregator" {
  #checkov:skip=CKV_AWS_297:Schedule input is an empty non-sensitive event; customer-managed KMS encryption adds recurring cost.
  name                         = local.aggregator_schedule
  description                  = "Run workforce analytics aggregation daily at 01:00 Asia/Kolkata."
  schedule_expression          = "cron(30 19 * * ? *)"
  schedule_expression_timezone = "UTC"
  state                        = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.aggregator.arn
    role_arn = aws_iam_role.scheduler_execution.arn
    input    = jsonencode({})

    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 2
    }
  }
}
