terraform {
  backend "s3" {
    bucket       = "meansward-tfstate-548088752665-eu-central-1"
    key          = "meansward/terraform.tfstate"
    region       = "eu-central-1"
    encrypt      = true
    use_lockfile = true
  }
}
