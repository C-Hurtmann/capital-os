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

resource "aws_cognito_identity_provider" "google" {
  user_pool_id  = aws_cognito_user_pool.main.id
  provider_name = "Google"
  provider_type = "Google"

  provider_details = {
    client_id        = var.google_client_id
    client_secret    = var.google_client_secret
    authorize_scopes = "openid email profile"
  }

  attribute_mapping = {
    email          = "email"
    email_verified = "email_verified"
    username       = "sub"
  }
  lifecycle {
    ignore_changes = [
      provider_details["attributes_url"],
      provider_details["attributes_url_add_attributes"],
      provider_details["authorize_url"],
      provider_details["oidc_issuer"],
      provider_details["token_request_method"],
      provider_details["token_url"],
    ]
  }
}

resource "aws_cognito_resource_server" "api" {
  user_pool_id = aws_cognito_user_pool.main.id
  identifier   = "${local.stack_id}-api"
  name         = "Capital OS API"

  scope {
    scope_name        = "access"
    scope_description = "Access Capital OS API"
  }
}

# resource "aws_cognito_user_pool_client" "frontend" {
#   name         = "${local.stack_id}-frontend"
#   user_pool_id = aws_cognito_user_pool.main.id
#
#   generate_secret = false
#
#   supported_identity_providers = [
#     aws_cognito_identity_provider.google.provider_name
#   ]
#
#   allowed_oauth_flows_user_pool_client = true
#   allowed_oauth_flows                  = ["code"]
#
#   allowed_oauth_scopes = [
#     "openid",
#     "email",
#     "${aws_cognito_resource_server.api.identifier}/access"
#   ]
#
#   explicit_auth_flows = []
#
#   callback_urls = [var.frontend_callback_url]
#   logout_urls   = [var.frontend_logout_url]
#
#   access_token_validity  = 5
#   id_token_validity      = 5
#   refresh_token_validity = 12
#
#   token_validity_units {
#     access_token  = "minutes"
#     id_token      = "minutes"
#     refresh_token = "hours"
#   }
#
#   enable_token_revocation       = true
#   prevent_user_existence_errors = "ENABLED"
#
#   refresh_token_rotation {
#     feature                    = "ENABLED"
#     retry_grace_period_seconds = 5
#   }
# }