# Project brief: Workforce Analytics & Org Intelligence Dashboard

**Repo:** https://github.com/amit-cloudops-ai/workforce-analytics-platform  
**Delivery owner:** Amit (@amit-cloudops-ai), sole active maintainer  
**Contributors:** External contributors and reviewers are welcome, but access, workstream claims and availability are not delivery dependencies  
**Timeline:** 4 weeks (adjustable) · **Cost objective:** target $0 where eligible, not guaranteed · **Target region:** ap-south-1 (subject to service and account eligibility)

## What we are building
A production-targeted analytics dashboard for HR and leadership (not yet deployed): headcount trends (hires vs departures), leave utilisation, recruitment funnel, top-10 attrition risk with explanations, a live org chart, and a system-health panel. V1 uses synthetic workforce data only. The target architecture is serverless and cost-constrained, built with Terraform, deployed through GitHub Actions and secured with Cognito. AWS eligibility and pricing must be verified before provisioning.

## What "done" means
The checklist in `docs/12-definition-of-done.md`. The project is complete only when every production acceptance item is verified with evidence.

## How the system works
Seeded DynamoDB tables → daily Lambda aggregates metrics and scores attrition risk → results in an analytics table → API Gateway + Lambdas serve them (Cognito login required) → static dashboard on CloudFront/S3 draws charts (Chart.js) and the org chart (D3).

## Logical work areas
| Area | Scope |
|---|---|
| Platform | Terraform, CI/CD, Cognito, CloudFront, alarms, runbook, releases |
| Data & aggregation | Seed script, aggregator, risk scoring, golden tests |
| API & frontend | Shared library, API Lambdas, contract tests, dashboard |

These are planning boundaries, not staffing assignments. The project lead owns integration, contract decisions and delivery. Contributors may pick up scoped issues when available; no phase waits for an external owner.

## How we work
1. Read `AGENTS.md` and the relevant phase/issue acceptance criteria.
2. One issue = one branch = one PR; use the allowed paths recorded on the issue.
3. Run `make verify` before and after changes. PR title: `WFA-<id>: summary`.
4. Do not push directly to `main`.
5. Contract changes require an ADR, producer/consumer review, tests and project-lead approval.
6. Never create AWS resources before the Phase 7 release-readiness gate.

## Current execution
- Phase 0: repository audit and GitHub governance; administrative settings and evidence remain outstanding.
- Phase 1: complete. Schemas/fixtures (#1), six API mocks (#42), approved Executive Signal direction (#43), and accepted contract clarifications/ADR-0010 (#45) are merged.
- Phase 2: complete. WFA-009 seed generator (#52) and WFA-010 schema/integrity/moto tests (#60) are merged. The deterministic local-only dataset contains 94 employees, 166 leave records and 300 recruitment events; its SHA-256 is `5c8a43ff130332e78bdd3956528b1aab169e0f84162a8cbcc9c89b324084c9b3`.
- Phase 3: complete. WFA-011–WFA-016 are merged in PRs #68–#73: headcount, leave utilisation, recruitment funnel, documented attrition-risk scoring, 12-month aggregator, bounded DynamoDB retries, EMF and golden regression fingerprints. The moto-backed golden suite pins 580 analytics rows and 80 risk rows. Latest CI passed with 86 tests; no AWS credentials/resources were used.
- Phase 4: not started. OpenAPI and six mock payloads exist, but shared auth/runtime and API Lambda handlers are not implemented.
- Phase 5: not started. Executive Signal design and mocks exist, but the SPA, PKCE login and dashboard components are not implemented. See `docs/06-sdlc-roadmap.md` for the phase ledger.
