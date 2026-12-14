terraform {
  required_version = ">= 1.6"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.6"
    }
  }

  # Remote state: create the bucket + table once (see docs/DEPLOY.md), then uncomment.
  # backend "s3" {
  #   bucket         = "taskflow-tfstate-<your-account-id>"
  #   key            = "taskflow/terraform.tfstate"
  #   region         = "ap-south-1"
  #   dynamodb_table = "taskflow-tf-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.region

  default_tags {
    tags = {
      Project   = var.project
      ManagedBy = "terraform"
    }
  }
}
