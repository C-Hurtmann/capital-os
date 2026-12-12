locals {
  stack_id    = "meansward"
  domain_name = trimsuffix(aws_route53_zone.main.name, ".")
  domain_url  = "https://${local.domain_name}"
}

