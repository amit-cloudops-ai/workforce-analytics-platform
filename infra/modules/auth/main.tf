locals {
  domain_prefix = "wfa-${var.environment}-amit-cloudops"
}

resource "aws_cognito_user_pool" "this" {
  name                     = "wfa-${var.environment}-users"
  user_pool_tier           = "LITE"
  username_attributes      = ["email"]
  auto_verified_attributes = ["email"]
  mfa_configuration        = "OFF"
  deletion_protection      = var.environment == "prod" ? "ACTIVE" : "INACTIVE"

  admin_create_user_config {
    allow_admin_create_user_only = true
  }

  password_policy {
    minimum_length                   = 12
    require_lowercase                = true
    require_numbers                  = true
    require_symbols                  = true
    require_uppercase                = true
    temporary_password_validity_days = 7
  }

  account_recovery_setting {
    recovery_mechanism {
      name     = "verified_email"
      priority = 1
    }
  }

  tags = var.tags
}

resource "aws_cognito_user_group" "hr_admin" {
  name         = "HR_Admin"
  user_pool_id = aws_cognito_user_pool.this.id
  description  = "Human Resources administrators."
  precedence   = 1
}

resource "aws_cognito_user_group" "leadership" {
  name         = "Leadership"
  user_pool_id = aws_cognito_user_pool.this.id
  description  = "Leadership dashboard users."
  precedence   = 2
}

resource "aws_cognito_user_pool_client" "spa" {
  name         = "wfa-${var.environment}-spa"
  user_pool_id = aws_cognito_user_pool.this.id

  generate_secret               = false
  prevent_user_existence_errors = "ENABLED"
  supported_identity_providers  = ["COGNITO"]

  allowed_oauth_flows_user_pool_client = length(var.callback_urls) > 0
  allowed_oauth_flows                  = length(var.callback_urls) > 0 ? ["code"] : []
  allowed_oauth_scopes                 = length(var.callback_urls) > 0 ? ["openid", "email", "profile"] : []
  callback_urls                        = var.callback_urls
  logout_urls                          = var.logout_urls

  # Dev only: lets scripts/smoke.sh sign in the demo users with AWS admin credentials.
  explicit_auth_flows = concat(
    ["ALLOW_USER_SRP_AUTH", "ALLOW_REFRESH_TOKEN_AUTH"],
    var.environment == "dev" ? ["ALLOW_ADMIN_USER_PASSWORD_AUTH"] : []
  )

  access_token_validity  = 60
  id_token_validity      = 60
  refresh_token_validity = 7

  token_validity_units {
    access_token  = "minutes"
    id_token      = "minutes"
    refresh_token = "days"
  }
}

resource "aws_cognito_user_pool_domain" "this" {
  domain       = local.domain_prefix
  user_pool_id = aws_cognito_user_pool.this.id
}
