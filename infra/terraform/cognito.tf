resource "aws_cognito_user_pool" "main" {
  name                = "${local.stack_id}-users"
  user_pool_tier      = "ESSENTIALS"
  deletion_protection = "ACTIVE"

  admin_create_user_config {
    allow_admin_create_user_only = true
  }
}

data "aws_caller_identity" "current" {}

resource "aws_cognito_user_pool_domain" "main" {
  domain = "${local.stack_id}-login-${data.aws_caller_identity.current.account_id}"

  user_pool_id          = aws_cognito_user_pool.main.id
  managed_login_version = 2
}

