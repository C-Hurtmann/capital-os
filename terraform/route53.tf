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
