output "url" {
  description = "HTTPS API Gateway base URL."
  value       = aws_apigatewayv2_api.this.api_endpoint
}

output "api_id" {
  description = "HTTP API identifier used by health metrics."
  value       = aws_apigatewayv2_api.this.id
}

output "stage_name" {
  description = "HTTP API stage name used in CloudWatch dimensions."
  value       = aws_apigatewayv2_stage.default.name
}

output "function_names" {
  description = "Stable names of the three API Lambda functions."
  value = {
    api_metrics   = aws_lambda_function.api["api_metrics"].function_name
    api_attrition = aws_lambda_function.api["api_attrition"].function_name
    api_org       = aws_lambda_function.api["api_org"].function_name
  }
}
