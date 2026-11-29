resource "aws_iam_role_policy" "github_terraform_state" {
  name = "${local.stack_id}-github-terraform-state"
  role = aws_iam_role.github_terraform.id

  policy = data.aws_iam_policy_document.github_terraform_state.json
}

data "aws_iam_policy_document" "github_terraform_state" {
  statement {
    sid     = "ListTerraformState"
    effect  = "Allow"
    actions = ["s3:ListBucket"]
    resources = [
      "arn:aws:s3:::capital-os-tfstate-548088752665-eu-central-1"
    ]

    condition {
      test     = "StringEquals"
      variable = "s3:prefix"
      values = [
        "capital-os/terraform.tfstate",
        "capital-os/terraform.tfstate.tflock"
      ]
    }
  }

  statement {
    sid     = "ReadWriteTerraformState"
    effect  = "Allow"
    actions = ["s3:GetObject", "s3:PutObject"]
    resources = [
      "arn:aws:s3:::capital-os-tfstate-548088752665-eu-central-1/capital-os/terraform.tfstate"
    ]
  }

  statement {
    sid    = "ManageTerraformStateLock"
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject"
    ]
    resources = [
      "arn:aws:s3:::capital-os-tfstate-548088752665-eu-central-1/capital-os/terraform.tfstate.tflock"
    ]
  }
}

