# How it works (interview notes)

Read this before an interview. Each section answers a question you're likely to get.

## "Walk me through the project."

A FastAPI service stores tasks in PostgreSQL. I containerised it with a multi-stage Dockerfile and wrote the AWS infrastructure in Terraform: a VPC with public and private subnets, an Application Load Balancer, ECS Fargate for the containers and RDS for the database. GitHub Actions lints and tests every push, builds the image, starts it and checks `/health`, and on `main` pushes it to ECR and rolls it out to ECS. Prometheus scrapes `/metrics` and Grafana shows request rate, errors and latency.

## The request path

1. A client calls the ALB's public DNS name on port 80.
2. The ALB forwards to a healthy container on port 8000. Its security group is the only thing allowed to reach the API.
3. FastAPI validates the body with Pydantic (returning 422 on bad input), opens a DB session through the `get_db` dependency and runs the query through SQLAlchemy.
4. The API connects to RDS in a private subnet. The DB security group only accepts traffic from the API's security group.

## Why these choices

| Question | Answer |
|---|---|
| Why Fargate, not EC2? | There are no servers to patch or scale; I only define CPU and memory per task. For a small service it's simpler, and it scales per container. |
| Why no NAT gateway? | Tasks run in public subnets with public IPs, but their security group only accepts traffic from the ALB. A NAT gateway costs about $32 a month, so this keeps the demo cheap. In production I'd put tasks in private subnets behind a NAT or VPC endpoints. |
| How are secrets handled? | Terraform generates the DB password and stores the full `DATABASE_URL` as a SecureString in SSM Parameter Store. ECS injects it into the container at start, so it never appears in code, images or the task definition. |
| How does GitHub log in to AWS? | Through OIDC. GitHub issues a short-lived token, and AWS trusts it only for the `main` branch of this repo (the `sub` condition in `iam.tf`). There are no long-lived access keys to leak. |
| What if a deploy is broken? | The ECS deployment circuit breaker rolls back to the last working task definition if new tasks fail health checks. The pipeline also smoke-tests the image before it reaches AWS. |
| How does it scale? | An Application Auto Scaling target-tracking policy keeps average CPU near 60%, between 1 and 3 tasks. |
| Why multi-stage Docker? | The build stage compiles wheels. The final stage only installs them, so the image has no compilers, is smaller and has fewer vulnerabilities. It also runs as a non-root user. |
| Why `ignore_changes = [task_definition]`? | CI registers a new task definition on every deploy. Without this, the next `terraform apply` would roll the service back to the old one. |
| How would you add HTTPS? | Request an ACM certificate, add a 443 listener on the ALB with it, and redirect port 80 to 443. |
| What would you improve? | Alembic migrations instead of `create_all`, private subnets with VPC endpoints, a staging environment, a WAF on the ALB, and sending alerts to Slack via Alertmanager. |

## Monitoring

- `prometheus-fastapi-instrumentator` adds `http_requests_total` and `http_request_duration_seconds` to `/metrics`.
- `monitoring/alerts.yml` fires when the API is down for 1 minute, the 5xx rate is above 5%, or p95 latency is above 500 ms.
- p95 means 95% of requests were faster than this. It shows the slow outliers that an average hides.

## Terraform in one minute

- `terraform init` downloads providers, `plan` shows the diff, and `apply` makes it real.
- State records what exists. Remote state in S3 with a DynamoDB lock stops two people applying at once.
- `cidrsubnet(vpc_cidr, 8, i)` carves `/24` subnets out of the `/16`.

## Commands to know

```bash
docker compose up --build        # local stack
pytest -v                        # tests
terraform plan                   # preview infra changes
aws ecs describe-services --cluster taskflow-cluster --services taskflow-api
aws logs tail /ecs/taskflow-api --follow
```
