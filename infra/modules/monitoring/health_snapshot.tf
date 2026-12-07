locals {
  health_snapshot_function_name = var.compute_function_names.health_snapshot
  health_snapshot_policy = replace(
    file("${path.module}/../../policies/lambda-health-snapshot.json"),
    "__ACCOUNT_ID__",
    data.aws_caller_identity.current.account_id
  )
  all_function_names = merge(
    var.compute_function_names,
    var.api_function_names
  )
}

data "aws_iam_policy_document" "health_snapshot_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["lambda.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "health_snapshot" {
  name               = "wfa-${var.environment}-health-snapshot-execution-role"
  assume_role_policy = data.aws_iam_policy_document.health_snapshot_assume_role.json
  tags               = var.tags
}

resource "aws_iam_role_policy" "health_snapshot" {
  name   = "health-snapshot-runtime"
  role   = aws_iam_role.health_snapshot.id
  policy = local.health_snapshot_policy
}

resource "aws_cloudwatch_log_group" "health_snapshot" {
  name              = "/aws/lambda/${local.health_snapshot_function_name}"
  retention_in_days = 14
  tags              = var.tags
}

resource "aws_lambda_function" "health_snapshot" {
  function_name    = local.health_snapshot_function_name
  description      = "Persist a 15-minute API Gateway and Lambda health snapshot."
  role             = aws_iam_role.health_snapshot.arn
  runtime          = "python3.12"
  handler          = "handler.lambda_handler"
  architectures    = ["arm64"]
  memory_size      = 256
  timeout          = 30
  filename         = "${var.package_dir}/health_snapshot.zip"
  source_code_hash = filebase64sha256("${var.package_dir}/health_snapshot.zip")

  environment {
    variables = {
      ANALYTICS_TABLE       = "wfa-${var.environment}-analytics"
      API_ID                = var.api_id
      API_STAGE             = var.api_stage
      LAMBDA_FUNCTION_NAMES = join(",", values(local.all_function_names))
    }
  }

  tags       = var.tags
  depends_on = [aws_cloudwatch_log_group.health_snapshot, aws_iam_role_policy.health_snapshot]
}

resource "aws_scheduler_schedule" "health_snapshot" {
  #checkov:skip=CKV_AWS_297:Schedule input contains only the non-sensitive scheduled-time token; customer-managed KMS encryption adds recurring cost.
  name                = "wfa-${var.environment}-health-snapshot"
  description         = "Capture API Gateway and Lambda metrics every 15 minutes."
  schedule_expression = "rate(15 minutes)"
  state               = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = aws_lambda_function.health_snapshot.arn
    role_arn = var.scheduler_role_arn
    input    = jsonencode({ scheduled_time = "<aws.scheduler.scheduled-time>" })

    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 2
    }
  }
}
