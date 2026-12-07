data "aws_caller_identity" "current" {}

locals {
  functions = {
    api_metrics = {
      name        = "wfa-${var.environment}-api-metrics"
      zip_name    = "api_metrics.zip"
      policy_file = "lambda-api-metrics.json"
      environment = {
        ANALYTICS_TABLE = var.table_names.analytics
      }
    }
    api_attrition = {
      name        = "wfa-${var.environment}-api-attrition"
      zip_name    = "api_attrition.zip"
      policy_file = "lambda-api-attrition.json"
      environment = {
        ANALYTICS_TABLE      = var.table_names.analytics
        ATTRITION_RISK_TABLE = var.table_names.attrition_risk
      }
    }
    api_org = {
      name        = "wfa-${var.environment}-api-org"
      zip_name    = "api_org.zip"
      policy_file = "lambda-api-org.json"
      environment = {
        EMPLOYEES_TABLE = var.table_names.employees
      }
    }
  }

  routes = {
    headcount = { route_key = "GET /metrics/headcount", function_key = "api_metrics" }
    leave     = { route_key = "GET /metrics/leave", function_key = "api_metrics" }
    funnel    = { route_key = "GET /metrics/funnel", function_key = "api_metrics" }
    health    = { route_key = "GET /system/health", function_key = "api_metrics" }
    attrition = { route_key = "GET /attrition/top10", function_key = "api_attrition" }
    org       = { route_key = "GET /org/tree", function_key = "api_org" }
  }

  account_scoped_policies = {
    for key, function in local.functions :
    key => replace(
      file("${path.module}/../../policies/${function.policy_file}"),
      "__ACCOUNT_ID__",
      data.aws_caller_identity.current.account_id
    )
  }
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

resource "aws_iam_role" "api" {
  for_each = local.functions

  name               = "wfa-${var.environment}-${replace(each.key, "_", "-")}-execution-role"
  assume_role_policy = data.aws_iam_policy_document.lambda_assume_role.json
  tags               = var.tags
}

resource "aws_iam_role_policy" "api" {
  for_each = local.functions

  name   = "${replace(each.key, "_", "-")}-runtime"
  role   = aws_iam_role.api[each.key].id
  policy = local.account_scoped_policies[each.key]
}

resource "aws_cloudwatch_log_group" "api" {
  #checkov:skip=CKV_AWS_158:CloudWatch Logs uses AWS-owned encryption at rest; a customer-managed key adds cost for non-secret application logs.
  #checkov:skip=CKV_AWS_338:14-day retention is the approved low-cost operational window; application records remain in DynamoDB.
  for_each = local.functions

  name              = "/aws/lambda/${each.value.name}"
  retention_in_days = 14
  tags              = var.tags
}

resource "aws_lambda_function" "api" {
  #checkov:skip=CKV_AWS_50:X-Ray tracing is deferred; structured logs and CloudWatch metrics provide v1 observability without tracing charges.
  #checkov:skip=CKV_AWS_173:Only non-secret table names are environment variables; Lambda encrypts environment data at rest with an AWS-owned key.
  #checkov:skip=CKV_AWS_117:API handlers call public AWS service endpoints only; VPC/NAT would add recurring cost without private resources.
  #checkov:skip=CKV_AWS_116:API Gateway invokes these handlers synchronously; Lambda async DLQ semantics do not apply.
  #checkov:skip=CKV_AWS_272:Code signing is deferred; CI packages the functions from reviewed repository source and pinned build dependencies.
  for_each = local.functions

  function_name                  = each.value.name
  description                    = "Read-only Workforce Analytics ${replace(each.key, "_", " ")} API."
  role                           = aws_iam_role.api[each.key].arn
  runtime                        = "python3.12"
  handler                        = "handler.lambda_handler"
  architectures                  = ["arm64"]
  memory_size                    = 256
  timeout                        = 10
  reserved_concurrent_executions = 2
  filename                       = "${var.package_dir}/${each.value.zip_name}"
  source_code_hash               = filebase64sha256("${var.package_dir}/${each.value.zip_name}")

  environment {
    variables = each.value.environment
  }

  tags       = var.tags
  depends_on = [aws_cloudwatch_log_group.api, aws_iam_role_policy.api]
}

resource "aws_apigatewayv2_api" "this" {
  name          = "wfa-${var.environment}-api"
  protocol_type = "HTTP"
  tags          = var.tags

  dynamic "cors_configuration" {
    for_each = length(var.cors_origins) > 0 ? [1] : []
    content {
      allow_origins = var.cors_origins
      allow_methods = ["GET", "OPTIONS"]
      allow_headers = ["authorization", "content-type"]
      max_age       = 300
    }
  }
}

resource "aws_apigatewayv2_authorizer" "cognito" {
  api_id           = aws_apigatewayv2_api.this.id
  name             = "wfa-${var.environment}-cognito-jwt"
  authorizer_type  = "JWT"
  identity_sources = ["$request.header.Authorization"]

  jwt_configuration {
    audience = [var.user_pool_client_id]
    issuer   = "https://cognito-idp.${var.region}.amazonaws.com/${var.user_pool_id}"
  }
}

resource "aws_apigatewayv2_integration" "api" {
  for_each = aws_lambda_function.api

  api_id                 = aws_apigatewayv2_api.this.id
  integration_type       = "AWS_PROXY"
  integration_uri        = each.value.invoke_arn
  payload_format_version = "2.0"
  timeout_milliseconds   = 10000
}

resource "aws_apigatewayv2_route" "api" {
  for_each = local.routes

  api_id             = aws_apigatewayv2_api.this.id
  route_key          = each.value.route_key
  target             = "integrations/${aws_apigatewayv2_integration.api[each.value.function_key].id}"
  authorization_type = "JWT"
  authorizer_id      = aws_apigatewayv2_authorizer.cognito.id
}

resource "aws_lambda_permission" "api_gateway" {
  for_each = aws_lambda_function.api

  statement_id  = "AllowWfaHttpApiInvoke"
  action        = "lambda:InvokeFunction"
  function_name = each.value.function_name
  principal     = "apigateway.amazonaws.com"
  source_arn    = "${aws_apigatewayv2_api.this.execution_arn}/*/*"
}

resource "aws_cloudwatch_log_group" "access" {
  #checkov:skip=CKV_AWS_158:API Gateway access logs use CloudWatch Logs AWS-owned encryption at rest; a CMK adds cost.
  #checkov:skip=CKV_AWS_338:14-day retention is the approved low-cost operational window.
  name              = "/aws/apigateway/wfa-${var.environment}-api"
  retention_in_days = 14
  tags              = var.tags
}

resource "aws_apigatewayv2_stage" "default" {
  api_id      = aws_apigatewayv2_api.this.id
  name        = "$default"
  auto_deploy = true
  tags        = var.tags

  access_log_settings {
    destination_arn = aws_cloudwatch_log_group.access.arn
    format = jsonencode({
      requestId      = "$context.requestId"
      requestTime    = "$context.requestTime"
      httpMethod     = "$context.httpMethod"
      routeKey       = "$context.routeKey"
      status         = "$context.status"
      responseLength = "$context.responseLength"
      sourceIp       = "$context.identity.sourceIp"
    })
  }

  default_route_settings {
    throttling_burst_limit = 20
    throttling_rate_limit  = 10
  }

  depends_on = [aws_apigatewayv2_route.api]
}
