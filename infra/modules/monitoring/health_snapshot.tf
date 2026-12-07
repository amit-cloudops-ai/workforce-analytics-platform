data "aws_caller_identity" "current" {}

locals {
  health_snapshot_schedule_name = "wfa-${var.environment}-health-snapshot"
  health_snapshot_function_arn  = "arn:aws:lambda:${var.region}:${data.aws_caller_identity.current.account_id}:function:${var.compute_function_names.health_snapshot}"
  health_snapshot_schedule_arn  = "arn:aws:scheduler:${var.region}:${data.aws_caller_identity.current.account_id}:schedule/default/${local.health_snapshot_schedule_name}"
}

data "aws_iam_policy_document" "scheduler_assume_role" {
  statement {
    sid     = "AllowEventBridgeSchedulerAssumeRole"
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
      values   = [local.health_snapshot_schedule_arn]
    }
  }
}

resource "aws_iam_role" "health_snapshot_scheduler" {
  name               = "wfa-${var.environment}-health-snapshot-scheduler"
  assume_role_policy = data.aws_iam_policy_document.scheduler_assume_role.json
  tags               = var.tags
}

data "aws_iam_policy_document" "invoke_health_snapshot" {
  statement {
    sid       = "InvokeHealthSnapshotOnly"
    effect    = "Allow"
    actions   = ["lambda:InvokeFunction"]
    resources = [local.health_snapshot_function_arn]
  }
}

resource "aws_iam_role_policy" "health_snapshot_scheduler" {
  name   = "invoke-health-snapshot"
  role   = aws_iam_role.health_snapshot_scheduler.id
  policy = data.aws_iam_policy_document.invoke_health_snapshot.json
}

resource "aws_scheduler_schedule" "health_snapshot" {
  #checkov:skip=CKV_AWS_297:Schedule input contains only the non-sensitive scheduled-time token; a customer-managed key adds recurring KMS cost.
  name                         = local.health_snapshot_schedule_name
  description                  = "Capture API Gateway and Lambda metrics every 15 minutes."
  schedule_expression          = "rate(15 minutes)"
  schedule_expression_timezone = "UTC"
  state                        = "ENABLED"

  flexible_time_window {
    mode = "OFF"
  }

  target {
    arn      = local.health_snapshot_function_arn
    role_arn = aws_iam_role.health_snapshot_scheduler.arn
    input    = jsonencode({ scheduled_time = "<aws.scheduler.scheduled-time>" })

    retry_policy {
      maximum_event_age_in_seconds = 3600
      maximum_retry_attempts       = 2
    }
  }
}
