# TaskFlow API: a cloud-deployed task service with full CI/CD

A REST API for managing tasks, built with **FastAPI and PostgreSQL**. It is packaged with **Docker**, tested and deployed by **GitHub Actions**, runs on **AWS ECS Fargate** behind a load balancer, has its infrastructure written in **Terraform**, and is monitored with **Prometheus and Grafana**.

The point of the project is the full path from code to production: every push to `main` is linted, tested, built into a container, smoke-tested and rolled out to AWS with automatic rollback if the new version is unhealthy.

## Architecture

```mermaid
flowchart LR
    dev[Developer push] --> gha[GitHub Actions<br/>lint · test · build · smoke test]
    gha -- OIDC, no stored keys --> ecr[(Amazon ECR<br/>image registry)]
    gha -- new task definition --> ecs
    user[Client] --> alb[Application Load Balancer]
    subgraph VPC
      alb --> ecs[ECS Fargate<br/>API containers 1-3]
      ecs --> rds[(RDS PostgreSQL<br/>private subnet)]
    end
    ecs -. logs .-> cw[CloudWatch Logs]
    ssm[SSM Parameter Store<br/>DATABASE_URL] -. secret .-> ecs
```

## Features

- CRUD API for tasks with filtering, pagination and a stats endpoint, plus validation through Pydantic
- `/health` endpoint that checks the database, used by Docker, the load balancer and CI
- `/metrics` endpoint in Prometheus format: request rate, error rate and latency histograms
- Multi-stage Docker image that runs as a non-root user and has a built-in healthcheck
- One-command local stack: API, Postgres, Prometheus (with alert rules) and a ready-made Grafana dashboard
- Terraform for VPC, subnets, security groups, ALB, ECS Fargate, RDS, ECR, IAM and CPU autoscaling
- GitHub Actions pipeline: ruff lint, pytest, Terraform validate, Docker build and smoke test, then deploy to ECS
- Secure by default: GitHub logs in to AWS with OIDC (no access keys), the DB password lives in SSM, and the DB sits in a private subnet reachable only from the API

## Tech stack

| Area | Tools |
|---|---|
| API | Python 3.12, FastAPI, SQLAlchemy 2, Pydantic |
| Database | PostgreSQL 16 (SQLite for tests) |
| Containers | Docker (multi-stage), Docker Compose |
| CI/CD | GitHub Actions, AWS OIDC |
| Cloud | AWS ECS Fargate, ECR, ALB, RDS, SSM, CloudWatch |
| IaC | Terraform |
| Monitoring | Prometheus, Grafana, alert rules |

## Run it locally

With Docker:

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| API docs (Swagger) | http://localhost:8000/docs |
| Prometheus | http://localhost:9090 |
| Grafana (admin / admin) | http://localhost:3000, dashboard "TaskFlow API" |

Without Docker:

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
uvicorn app.main:app --reload
pytest -v
```

## API

| Method | Path | What it does |
|---|---|---|
| GET | `/health` | Liveness and database check |
| POST | `/tasks` | Create a task |
| GET | `/tasks?status=todo&limit=20&offset=0` | List tasks |
| GET | `/tasks/stats` | Count of tasks by status |
| GET | `/tasks/{id}` | Get one task |
| PATCH | `/tasks/{id}` | Update some fields |
| DELETE | `/tasks/{id}` | Delete a task |
| GET | `/metrics` | Prometheus metrics |

```bash
curl -X POST localhost:8000/tasks -H "Content-Type: application/json" \
  -d '{"title": "Set up Terraform remote state", "priority": "high"}'
```

## Deploy to AWS

Step-by-step instructions are in [docs/DEPLOY.md](docs/DEPLOY.md). In short: `terraform apply`, add one GitHub secret, push to `main`.

## Project structure

```
app/                 FastAPI application
tests/               pytest suite
monitoring/          Prometheus config, alert rules, Grafana dashboard
terraform/           AWS infrastructure as code
.github/workflows/   CI/CD pipeline
docs/                Deployment guide and design notes
```

## Author

**Jithin Jacob Mathew**, B.Tech CSE, VIT Bhopal · [GitHub](https://github.com/jithinjacob07)
