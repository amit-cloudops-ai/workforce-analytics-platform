# Workforce Analytics & Org Intelligence Dashboard

[![CI/CD](https://github.com/amit-cloudops-ai/workforce-analytics-platform/actions/workflows/ci-cd.yml/badge.svg?branch=main)](https://github.com/amit-cloudops-ai/workforce-analytics-platform/actions/workflows/ci-cd.yml)

A serverless HR analytics platform on AWS. A daily job turns workforce records into metrics and a transparent attrition-risk score; a Cognito-protected dashboard shows headcount, leave, recruitment, risk, an interactive org chart and live system health. All infrastructure is Terraform, deployed by GitHub Actions through OIDC with no stored AWS keys.

> **Dev was redeployed on 2026-12-22 for the production-hardening sprint** (ap-south-1). Prod remains removed. `docs/16-dev-operations.md` explains how to rebuild or tear down an environment.

All data is **synthetic**. 

| | |
|---|---|
| **Status** | v1.0.0 was released and evaluated, then the AWS environments were removed. Evidence: [definition of done](docs/12-definition-of-done.md). |
| **Region** | `ap-south-1` (Mumbai) |
| **Cost** | Designed around free-tier allowances; not a guaranteed $0 bill. See [free-tier guardrails](docs/08-free-tier-guardrails.md). |
| **Maintainer** | [@amit-cloudops-ai](https://github.com/amit-cloudops-ai) |

## Screenshots (taken from the live system before removal)

| Overview | Recruitment funnel and risk distribution |
|---|---|
| ![Workforce overview with headcount and leave charts](docs/img/overview.png) | ![Recruitment funnel and attrition risk doughnut](docs/img/funnel-risk.png) |
| **Attrition review with contributing factors** | **Organisation chart search** |
| ![Top ten attrition risk table](docs/img/attrition.png) | ![Org chart with a searched employee highlighted](docs/img/organisation.png) |
| **Sign-in** | **System health during a game day** |
| ![Sign-in page](docs/img/login.png) | ![System health showing injected errors](docs/img/gameday-health.png) |

## What it does

- **Headcount trend:** monthly hires and departures per department, 12 months
- **Leave utilisation:** current month against the 3-month average per department
- **Recruitment funnel:** received → shortlisted → interviewed → offered → joined
- **Attrition risk:** top 10 employees with the factors behind each score
- **Org chart:** interactive, searchable tree built from `manager_id`
- **System health:** API requests, 5xx errors, Lambda errors and the last aggregation run
- **Access control:** only the `HR_Admin` and `Leadership` Cognito groups; anyone else gets HTTP 403

## Architecture

![Data flow between DynamoDB, Lambda, API Gateway, Cognito, CloudFront and S3](docs/img/architecture.png)

CloudFront serves a static single-page app from a private S3 bucket. Users sign in through the Cognito hosted UI (authorization code with PKCE). An API Gateway HTTP API with a JWT authorizer fronts three read-only Lambdas. EventBridge Scheduler runs the aggregator daily at 01:00 IST and a health snapshot every 15 minutes. CloudWatch alarms notify by email through SNS. Full detail: [architecture](docs/02-architecture.md).

## Attrition risk score

`risk = 0.40 × performance + 0.35 × leave + 0.25 × tenure` → Low 0-39.9, Medium 40-64.9, High 65-100. Details: [scoring](docs/04-scoring.md).

**Limitations:** dummy data; weights are judgement-based, not learned; high leave is a proxy, not proof of disengagement; scores must never be used for real employment decisions without human review.

## Repository map

| Path | Purpose |
|---|---|
| `docs/` | Requirements, architecture, data model, API contract, runbook, decision records |
| `infra/` | Terraform modules, `dev` and `prod` environments, bootstrap script, IAM policies |
| `services/` | Aggregator, health snapshot and three API Lambdas with shared auth/HTTP code |
| `data/` | Deterministic synthetic data generator |
| `frontend/` | Static app (plain JavaScript, Chart.js, D3); `?mock=1` runs it on sample data |
| `tests/` | Unit, contract, golden and security tests |
| `scripts/` | Verify, package, load data, create users, smoke test |
| `AGENTS.md` | Rules for every human or AI contributor |

## Run it

```bash
make verify                        # structure, contracts, lint, tests, terraform validate
make seed                          # local summary of the synthetic dataset (no AWS)
python3 scripts/load_seed.py dev   # load data into a deployed environment
bash scripts/create_users.sh dev   # create demo users
bash scripts/smoke.sh dev          # end-to-end check
```

First-time AWS setup: [bootstrap guide](docs/09-bootstrap-console-guide.md). Daily operation and teardown: [dev operations](docs/16-dev-operations.md).

## License

MIT. See [`LICENSE`](LICENSE).

## Production hardening sprint

Hardened for production in the [production-hardening sprint](https://github.com/amit-cloudops-ai/production-hardening-sprint): X-Ray tracing on every Lambda, least-privilege IAM (before/after in [`docs/iam/wfa.md`](https://github.com/amit-cloudops-ai/production-hardening-sprint/blob/main/docs/iam/wfa.md)), alarms on error rate > 5 % and P95 > 3 s feeding SNS email, a unified CloudWatch dashboard, a cost optimisation and an Artillery load test. Runbook: [`docs/runbooks/wfa.md`](https://github.com/amit-cloudops-ai/production-hardening-sprint/blob/main/docs/runbooks/wfa.md).

**CI/CD** ([`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml)): Build (package the Lambda zips) → Test (`ruff` + `pytest`: unit, contract, golden and IAM policy tests) → Deploy (AWS CLI `update-function-code --publish`, then a 401 health check on the protected API). Deploy runs only on pushes to `main` and `needs: test`, so a failing test blocks it. It assumes the repository variable `AWS_DEPLOY_ROLE_ARN` (role `wfa-github-cicd-deploy`: GitHub OIDC, `main` only, Lambda code updates on `wfa-dev-*` only). Infrastructure changes still go through Terraform (`plan.yml` / `deploy.yml`).
