# Workforce Analytics & Org Intelligence Dashboard

<p align="center">
  <img
    src="docs/AWS%20Workforce%20Analytics%20Dashboard%20Architecture.png"
    alt="AWS architecture diagram for the Workforce Analytics and Org Intelligence Dashboard"
    width="100%"
  />
</p>

**A serverless workforce analytics platform being built for a controlled production deployment.**
A daily pipeline aggregates workforce metrics and computes a transparent attrition-risk score per employee. A Cognito-protected dashboard visualises headcount, leave, recruitment and risk, with an interactive org chart and a live system-health panel. Everything is infrastructure-as-code, deployed through CI/CD using GitHub OIDC, and designed to run inside the AWS free tier.

| | |
|---|---|
| **Status** | Pre-production. GitHub-first implementation and review are in progress; no production deployment has been verified. See [`docs/13-phase-0-audit.md`](docs/13-phase-0-audit.md) and [`docs/06-sdlc-roadmap.md`](docs/06-sdlc-roadmap.md). |
| **Region** | `ap-south-1` (Mumbai) |
| **Cost objective** | Target $0 where account eligibility and current service allowances permit; not a guaranteed bill. See [`docs/08-free-tier-guardrails.md`](docs/08-free-tier-guardrails.md). |
| **Maintainer** | [@amit-cloudops-ai](https://github.com/amit-cloudops-ai); external contributors and reviews are optional |

## Planned dashboard capabilities

- **Headcount trend:** monthly hires vs departures per department
- **Leave utilisation:** % of leave quota used per department, current month vs 3-month average
- **Recruitment funnel:** received → shortlisted → interviewed → offered → joined
- **Attrition risk:** top 10 employees by risk score with contributing factors
- **Live org chart:** interactive tree built from `manager_id`
- **System health:** API Gateway request counts and Lambda errors

## Delivery status

**Phases 1–3 are complete on `main`.** Phase 3 (WFA-011–WFA-016, PRs #68–#73) implements headcount, leave utilisation, recruitment funnel, attrition-risk scoring and the idempotent 12-month aggregator. The golden suite pins 580 analytics rows and 80 risk rows; latest main CI passed with 86 tests. **Phase 4 implementation is now present on branch `wfa-19-phase4-backend-api` but is not yet CI-verified or merged**: the shared Lambda library, three API handlers, six endpoint routes and Moto/OpenAPI contract tests are implemented on that branch. Phase 5 frontend/dashboard work has not started. The project remains pre-production; AWS provisioning is prohibited until the Phase 7 release-readiness gate.

## Architecture

The image above is the target AWS architecture, not evidence of a live deployment. The Mermaid diagram below is the editable logical data-flow view.

```mermaid
flowchart LR
  subgraph Source["Seeded HRMS data (DynamoDB)"]
    E[(employees)]
    L[(leave_records)]
    R[(recruitment_events)]
  end
  EB1[EventBridge daily] --> AGG[Lambda: aggregator]
  Source --> AGG
  AGG --> A[(analytics)]
  AGG --> AR[(attrition_risk)]
  EB2[EventBridge 15 min] --> HS[Lambda: health_snapshot]
  CW[CloudWatch metrics] --> HS --> A
  U[HR / Leadership] --> CF[CloudFront] --> S3[S3 static SPA]
  U -- login --> COG[Cognito Hosted UI]
  U --> APIGW[API Gateway HTTP API + JWT authorizer]
  APIGW --> API[Lambdas: api_metrics, api_attrition, api_org]
  API --> A
  API --> AR
  API --> E
```

Full detail: [`docs/02-architecture.md`](docs/02-architecture.md)

## Repository map

| Path | Purpose |
|---|---|
| `docs/` | The full plan: charter, requirements, architecture, data model, scoring, API contract, roadmap, runbook |
| `docs/adr/` | Architecture Decision Records |
| `infra/` | Terraform scaffolding and module placeholders; deployment implementation is pending |
| `services/` | Aggregator is implemented (`services/aggregator`: headcount, leave, funnel, risk, DynamoDB IO and handler); API and health-snapshot handlers remain pending |
| `data/` | Schemas/fixtures (#1), deterministic synthetic seed generator (#52) and seed integrity/moto tests (#60) are merged; Phase 2 complete |
| `frontend/` | Frontend scaffold; six OpenAPI-aligned mock responses are in WFA-006 PR #42, merged |
| `tests/` | 86 tests pass; includes Phase 3 analytics, aggregator moto/idempotency and golden-output fingerprints (`tests/golden/`) |
| `scripts/` | `verify.sh`, `package.sh`, `create_github_issues.py` |
| `AGENTS.md` | **Rules every AI/human contributor must follow** |

## Start here

1. Read [`docs/00-project-charter.md`](docs/00-project-charter.md) (goal and finish line).
2. Read [`docs/07-team-and-workstreams.md`](docs/07-team-and-workstreams.md) for logical work areas; workstream claims are optional.
3. Read [`AGENTS.md`](AGENTS.md) and [`docs/CHATGPT_BUILDER_PLAYBOOK.md`](docs/CHATGPT_BUILDER_PLAYBOOK.md) before contributing.
4. Pick an issue from the board (backlog: [`docs/BACKLOG.md`](docs/BACKLOG.md)).
5. Run `make verify` before every push.

## Quick commands

```
make help      # list targets
make verify    # repo structure + contract + lint + tests + terraform validate
make package   # build Lambda zips into build/
make seed            # print deterministic synthetic dataset summary (local-only; no AWS)
```

## Attrition risk score (summary)

`risk = 0.40 x performance + 0.35 x leave + 0.25 x tenure` → Low 0-39, Medium 40-64, High 65-100.
Inputs, weights and thresholds are documented in [`docs/04-scoring.md`](docs/04-scoring.md). It is a transparent heuristic on **dummy data**, not a predictive model.

## License

MIT. See [`LICENSE`](LICENSE).
