# Deploying TaskFlow to AWS

> **Cost warning.** The load balancer and RDS cost money even when idle (roughly ₹1,500–2,500 a month outside the free tier). Deploy, take screenshots for your portfolio, then run `terraform destroy`.

## 1. Prerequisites

- An AWS account and the AWS CLI, logged in (`aws configure`)
- Terraform 1.6 or newer
- This repo pushed to GitHub as `jithinjacob07/taskflow-api` (or change `github_repo` in `terraform/variables.tf`)

## 2. (Optional) Remote state

Terraform keeps track of what it created in a state file. For team use, keep it in S3 with a DynamoDB lock:

```bash
aws s3 mb s3://taskflow-tfstate-<account-id> --region ap-south-1
aws dynamodb create-table --table-name taskflow-tf-locks \
  --attribute-definitions AttributeName=LockID,AttributeType=S \
  --key-schema AttributeName=LockID,KeyType=HASH --billing-mode PAY_PER_REQUEST
```

Then uncomment the `backend "s3"` block in `terraform/providers.tf`.

## 3. Create the infrastructure

```bash
cd terraform
terraform init
terraform plan
terraform apply
```

Note the outputs: `api_url`, `ecr_repository_url` and `github_deploy_role_arn`.

The ECS service starts before an image exists, so push a first image by hand:

```bash
aws ecr get-login-password --region ap-south-1 | docker login --username AWS --password-stdin <registry part of ecr_repository_url>
docker build -t <ecr_repository_url>:latest .
docker push <ecr_repository_url>:latest
```

## 4. Connect GitHub Actions

In the GitHub repo, go to **Settings → Secrets and variables → Actions**:

- **Secret** `AWS_DEPLOY_ROLE_ARN` = the `github_deploy_role_arn` output
- **Variable** `DEPLOY_ENABLED` = `true`

Push to `main`. The pipeline builds, pushes and deploys, then waits until the new containers are healthy. If they fail their health checks, ECS rolls back to the previous version.

Open `api_url` + `/docs` to see the live API.

## 5. Tear down

```bash
cd terraform
terraform destroy
```
