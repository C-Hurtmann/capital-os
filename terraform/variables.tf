variable "aws_region" {
  description = "AWS region for Capital OS infrastructure."
  type        = string
  default     = "eu-central-1"
}

variable "backend_commit_sha" {
  description = "Git commit SHA of the backend image."
  type        = string
}

variable "google_client_id" {
  description = "Google OAuth 2.0 client ID."
  type        = string
}

variable "google_client_secret" {
  description = "Google OAuth 2.0 client secret."
  type        = string
  sensitive   = true
}