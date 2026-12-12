resource "aws_route53_zone" "main" {
  name    = "meansward.com"
  comment = "HostedZone created by Route53 Registrar"

  lifecycle {
    prevent_destroy = true
  }
}

import {
  to = aws_route53_zone.main
  id = "Z08977201IS9B6ALSEE9M"
}

resource "aws_route53_record" "frontend" {
  for_each = toset(["A", "AAAA"])

  zone_id = aws_route53_zone.main.zone_id
  name    = aws_route53_zone.main.name
  type    = each.value

  alias {
    name                   = aws_cloudfront_distribution.main.domain_name
    zone_id                = aws_cloudfront_distribution.main.hosted_zone_id
    evaluate_target_health = false
  }
}