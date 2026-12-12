resource "aws_lambda_function" "api" {
  function_name = "${local.stack_id}-api"

  package_type = "Image"
  image_uri    = "${aws_ecr_repository.backend.repository_url}:${var.backend_commit_sha}"

  role          = aws_iam_role.api.arn
  architectures = ["x86_64"]

  memory_size = 256
  timeout     = 10

  image_config {
    command = ["app.lambda_handler.handler"]
  }

  depends_on = [
    aws_iam_role_policy_attachment.api_logs
  ]
}

resource "aws_lambda_function" "cognito_pre_sign_up" {
  function_name = "${local.stack_id}-cognito-pre-sign-up"

  package_type = "Image"
  image_uri    = "${aws_ecr_repository.backend.repository_url}:${var.backend_commit_sha}"

  role          = aws_iam_role.cognito_pre_sign_up.arn
  architectures = ["x86_64"]

  memory_size = 128
  timeout     = 3

  image_config {
    command = ["app.auth.pre_sign_up.lambda_handler"]
  }

  depends_on = [
    aws_iam_role_policy_attachment.cognito_pre_sign_up_logs
  ]
}

resource "aws_lambda_permission" "cognito_pre_sign_up" {
  statement_id  = "AllowCognitoInvoke"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.cognito_pre_sign_up.function_name
  principal     = "cognito-idp.amazonaws.com"

  source_arn     = aws_cognito_user_pool.main.arn
  source_account = data.aws_caller_identity.current.account_id
}