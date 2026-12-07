# Workforce Analytics & Org Intelligence Dashboard

<p align="center">
  <img
    src="docs/AWS%20Workforce%20Analytics%20Dashboard%20Architecture.png"
    alt="AWS architecture diagram for the Workforce Analytics and Org Intelligence Dashboard"
    width="100%"
  />
</p>

**A serverless workforce analytics platform being built for a controlled production deployment.**
A daily pipeline aggregates workforce metrics and computes a transparent attrition-risk score per employee. A Cognito-protected dashboard visualises headcount, leave, recruitment and risk, with an interactive org chart and a live system-health panel. Everything is infrastructure-as-code, deployed through CI/CD using GitHub OIDC, and designed to minimize AWS spend; actual cost depends on regional pricing and account-shared free-tier usage.

| | |
|---|---|
| **Status** | Pre-production. Phases 1–7 are complete and merged on `main`; production deployment has not been verified. Phase 8 AWS account/cost readiness is in progress, and Phase 9 concrete Terraform modules remain before provisioning. See [`docs/13-phase-0-audit.md`](docs/13-phase-0-audit.md) and [`docs/06-sdlc-roadmap.md`](docs/06-sdlc-roadmap.md). |
| **Region** | `ap-south-1` (Mumbai) |
| **Cost objective** | Target $0 where account eligibility and current service allowances permit; not a guaranteed bill. See [`docs/08-free-tier-guardrails.md`](docs/08-free-tier-guardrails.md). |
| **Maintainer** | [@amit-cloudops-ai](https://github.com/amit-cloudops-ai); external contributors and reviews are optional |

## Dashboard capabilities

- **Headcount trend:** monthly hires vs departures per department
- **Leave utilisation:** % of leave quota used per department, current month vs 3-month average
- **Recruitment funnel:** received → shortlisted → interviewed → offered → joined
- **Attrition risk:** top 10 employees by risk score with contributing factors
- **Live org chart:** interactive tree built from `manager_id`
- **System health:** API Gateway request counts and Lambda errors

## Delivery status

**Phases 1–5 are implemented and merged on `main`.** Phase 4 (PR #77, `600e4a4`) delivers the shared Lambda auth/HTTP library and six read-only API routes. Phase 5 (WFA-026–WFA-031, PRs #78–#83) delivers the responsive Executive Signal SPA, Cognito PKCE client path, six read-only API routes, with visualisations for headcount, leave, recruitment funnel and attrition risk, sortable attrition review with factor details, interactive D3 organisation chart, and guarded 60-second system-health widget. The six existing mock payloads power `?mock=1`; live Cognito sign-in and hosted-site smoke tests await WFA-018 and WFA-032 infrastructure. Phase 0 governance (WFA-001) and Phase 6 security/accessibility/reliability are complete; Phase 7 release readiness (WFA-046) is complete. Phase 8 account readiness remains open for full inventory, remaining legacy alarm cleanup, Mumbai pricing, state bucket and GitHub OIDC roles. Phase 9 Terraform resource modules are not yet complete; WFA-025 health-snapshot code is merged, but its Lambda resource is wired when WFA-017 compute is implemented. No AWS application infrastructure has been provisioned.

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
| `services/` | Aggregator and read-only API handlers are implemented (`services/aggregator`, `services/api_metrics`, `services/api_attrition`, `services/api_org`, `services/shared`); the scheduled health-snapshot Lambda remains pending |
| `data/` | Schemas/fixtures (#1), deterministic synthetic seed generator (#52) and seed integrity/moto tests (#60) are merged; Phase 2 complete |
| `frontend/` | Static SPA shell, Cognito PKCE client, six-route API client, Chart.js views, sortable attrition table, D3 org chart and system-health widget; six OpenAPI-aligned mock responses support `?mock=1` |
| `tests/` | Python unit/contract/golden suite covers the backend, OpenAPI contracts, Moto-backed handlers and analytics outputs; latest main CI is the source of truth for pass status |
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
