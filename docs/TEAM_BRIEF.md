# Project brief: Workforce Analytics & Org Intelligence Dashboard

**Repo:** https://github.com/amit-cloudops-ai/workforce-analytics-platform  
**Delivery owner:** Amit (@amit-cloudops-ai), sole active maintainer  
**Contributors:** External contributors and reviewers are welcome, but access, workstream claims and availability are not delivery dependencies  
**Timeline:** 4 weeks (adjustable) · **Cost objective:** target $0 where eligible, not guaranteed · **Target region:** ap-south-1 (subject to service and account eligibility)

## What we are building

A production-targeted analytics dashboard for HR and leadership (not yet deployed): headcount trends (hires vs departures), leave utilisation, recruitment funnel, top-10 attrition risk with explanations, a live org chart and a system-health panel. V1 uses synthetic workforce data only. The target architecture is serverless and cost-constrained, built with Terraform, deployed through GitHub Actions and secured with Cognito. AWS eligibility and pricing must be verified before provisioning.

## What "done" means

The checklist in `docs/12-definition-of-done.md`. The project is complete only when every production acceptance item is verified with evidence.

## How the system works

Seeded workforce data → daily aggregation and attrition scoring → read-only APIs → Cognito-authorised dashboard. The approved AWS architecture and deferred implementation gates are documented in `docs/02-architecture.md` and `docs/06-sdlc-roadmap.md`.

## Logical work areas

| Area | Scope |
|---|---|
| Platform | Terraform, CI/CD, Cognito, CloudFront, alarms, runbook and releases |
| Data & aggregation | Seed script, aggregator, risk scoring and golden tests |
| API & frontend | Shared library, API Lambdas, contract tests and dashboard |

These are planning boundaries, not staffing assignments. The project lead owns integration, contract decisions and delivery. Contributors may pick up scoped issues when available; no phase waits for an external owner.

## How we work

1. Read `AGENTS.md` and the relevant phase/issue acceptance criteria.
2. One issue = one branch = one PR; use only allowed paths.
3. Run `make verify` before and after changes. PR title: `WFA-<id>: summary`.
4. Do not push directly to `main`.
5. Contract changes require an ADR, producer/consumer review, tests and project-lead approval.
6. Never create AWS resources before the Phase 7 release-readiness gate.

## Current execution

- **Phase 0 — Repository governance:** complete. WFA-001 / issue #2 is closed. The active `protect-main` ruleset enforces PRs, nine required checks, conversation resolution and linear history; force pushes/deletions are blocked with no bypass actors. `dev` and `prod` environments exist; `prod` requires project-lead approval and is restricted to `v*` tags. Dependency graph, Dependabot, secret scanning and push protection are enabled. The approved single-maintainer exception means no independent reviewer is required.
- **Phase 1 — Product specification:** complete per roadmap. Schemas/fixtures (#1), six API mocks (#42), approved Executive Signal direction (#43), and contract clarifications/ADR-0010 (#45) are merged.
- **Phase 2 — Data layer:** complete per roadmap. WFA-009 seed generator (#52) and WFA-010 schema/integrity/Moto tests (#60) are merged. The deterministic local-only dataset contains 94 employees, 166 leave records and 300 recruitment events; its SHA-256 is `5c8a43ff130332e78bdd3956528b1aab169e0f84162a8cbcc9c89b324084c9b3`.
- **Phase 3 — Analytics:** complete per roadmap. WFA-011–WFA-016 are merged in PRs #68–#73: headcount, leave utilisation, recruitment funnel, documented attrition scoring, 12-month aggregator, bounded retries, EMF and golden regressions.
- **Phase 4 — Backend APIs:** complete per roadmap. PR #77 merged the shared auth/HTTP runtime and six read-only API routes with Cognito group-authorization checks and contract tests.
- **Phase 5 — Frontend/dashboard:** complete per roadmap. PRs #78–#83 merged the Executive Signal SPA, Cognito PKCE client path, charts, attrition review, D3 organisation chart, system-health view and mock mode. Live Cognito/hosting remain infrastructure-dependent.
- **Phase 6 — Testing/security/reliability:** complete on `main`. PRs #86 (WFA-033), #92 (WFA-003), #93 (WFA-035), #97 (WFA-047), #99 (WFA-048) and #103 (WFA-050) are merged; their issues are closed. Main CI #47621209162 passed 165 tests, 14 IAM policy tests, Checkov, pip-audit, Bandit, Gitleaks, Playwright/Lighthouse and Terraform fmt/validation. Terraform remains interface-only; no AWS plan ran.
- **Phase 7 — GitHub release readiness:** complete, subject to PR #105 being merged. WFA-001 settings and metadata sync were verified on 2026-12-07; issue #2 is closed. WFA-046 / issue #94 is the evidence-pack tracking item and closes when this documentation reconciliation is merged.
- **Phases 8–11:** deferred in order. AWS account/cost readiness, concrete Terraform resources, OIDC roles/deployment, live smoke tests, game day and v1.0.0 production release have not started.

**AWS status:** no AWS resources have been provisioned as part of the GitHub-first Phase 7 work. The production Definition of Done remains unverified.
