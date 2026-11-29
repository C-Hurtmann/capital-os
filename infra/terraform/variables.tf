variable "aws_region" {
  description = "AWS region for Capital OS infrastructure."
  type        = string
  default     = "eu-central-1"
}

variable "backend_image_tag" {
  description = "Git commit SHA of the backend image."
  type        = string
}