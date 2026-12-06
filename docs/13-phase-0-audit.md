# Repository implementation audit — 2026-12-06

## Executive result

**Repository status: Phases 1–6 complete on main; Phase 7 has project-lead approval but remains blocked on WFA-001 repository-administration evidence.** The application, analytics, API, dashboard, Terraform interface baseline, IAM policy baseline, accessibility checks, dependency audit, SAST and workflow security controls are merged. No AWS application infrastructure has been provisioned.

The project lead explicitly approved the Phase 6 implementation and Phase 7 report on 2026-12-06. The single-maintainer exception is recorded in WFA-001: no external independent reviewer is required. This does not waive actual branch ruleset, environment, code-security settings or evidence.

This audit replaces the stale 2026-12-05 implementation summary. It is a point-in-time record of repository metadata, source inventory, PR metadata and GitHub Actions check-runs inspected on 2026-12-06. A green check is evidence for the job that ran; it does not prove a skipped Terraform plan or a live AWS deployment.

## Current main baseline

- Repository: `amit-cloudops-ai/workforce-analytics-platform` (public; default branch `main`).
- Audited main SHA: `47c3a23ade43ed49bbb5db2ebe6450ef78b685b6`.
- Current main CI [#47621209162](https://github.com/amit-cloudops-ai/workforce-analytics-platform/actions/runs/47621209162) passed all applicable jobs; `pr-title` was skipped on the push event. Main deploy run [#47621209265](https://github.com/amit-cloudops-ai/workforce-analytics-platform/actions/runs/47621209265) completed in guarded mode; AWS credentials, Terraform plan/apply and frontend publication were skipped.
- No AWS application stack, remote state, frontend publication or production deployment is evidenced.

### Current source inventory

| Area | Evidence on main | Boundary |
|---|---|---|
| Data and seed | Schemas, fixtures, deterministic seed generator, seed validation and Moto tests merged | Synthetic-only data; no AWS writes |
| Analytics | Aggregator metrics, risk scoring, orchestration and golden regression tests merged | Local/Moto evidence, not a deployed schedule |
| API backend | Shared auth/HTTP library and metrics, attrition and organisation API handlers merged; PR #77 merge SHA recorded in roadmap | Cognito runtime wiring awaits Phase 9 |
| Frontend | SPA shell, CSS/JS views, PKCE client flow, charts, attrition review, D3 org chart, health view and mock fixtures present | Mock mode available; no live hosted site |
| Services | Aggregator, three API handlers and shared runtime present; `services/health_snapshot/` contains only a README | Health-snapshot Lambda is WFA-025 / Phase 9, not implemented |
| Terraform | Main has no concrete application resource modules; PR #92 adds dev/prod roots and six **interface-only** modules | No resources, remote state, plan or apply |
| IAM | PR #93 defines OIDC and Lambda policy JSON and CI tests | Policies not attached/validated against live AWS resources |

## Current issue and PR status

| Work item | GitHub item | Live state | Evidence |
|---|---|---|---|
| WFA-001 — repository governance | Issue #2 | Open / blocked | No active ruleset; `main` reports `protected: false`; environment/security settings unverified |
| WFA-033 — accessibility | PR #86 | Open, ready for review | Current `terraform`, `verify`, `secrets`, `pr-title` jobs succeeded; no formal approval |
| WFA-003 — Terraform root interface | PR #92 | Open, draft | Current `secrets`, `verify`, `pr-title`, `terraform`, `plan` jobs succeeded; optional plan skipped because role absent; no formal approval |
| WFA-035 — IAM/security CI | PR #93 | Open, draft | Current seven CI jobs succeeded; plan skipped because role absent; no formal approval |
| WFA-046 — Phase 7 evidence pack | Issue #94 | Open / in progress | Documentation-only report and status reconciliation branch |

PR #92 is stacked on PR #86; PR #93 is stacked on PR #92. They must be merged bottom-up after review and dependency closure. They are not complete based on branch CI alone.

## Accessibility evidence

PR #86 records Lighthouse Accessibility **100/100** at 360×800 and Playwright checks for drawer keyboard/focus behaviour, tab traversal and responsive widths. Its current four check jobs pass. These are pre-merge branch results, not current `main` code.

## Security and Terraform evidence

PR #93 adds Gitleaks, Checkov and custom IAM policy tests. Its policy tests report 14 tests; the current Checkov run reports two passed checks and zero failures. Those Checkov checks analyse the WFA-003 interface-only Terraform skeleton. They do not validate the actions required by concrete Phase 9 resource modules; no policies are attached to live roles.

The existing `.github/workflows/plan.yml` is outside PR #93's allowed paths. It requests `id-token: write` for pull-request events at workflow scope and lacks a same-repository-head guard. The optional plan role is absent, so current plan runs skip credentials and Terraform plan. Do not configure `AWS_ROLE_ARN_PLAN` until this workflow receives its own scoped, reviewed fork-boundary change and the trust condition is verified.

## Governance evidence

- `main`: `protected: false`.
- `/rulesets?per_page=100`: empty list.
- GitHub Environments `dev`/`prod`, deployment approvals/tag restrictions, secret scanning and push protection: not verifiable through this GitHub connection; treat as unverified, not enabled.
- Current labels endpoint returns only GitHub default labels. The metadata sync script from PR #49 is merged but has not been executed to apply WFA labels and Phase 0–11 milestones.
- CODEOWNERS assigns all paths to the sole maintainer. The single-maintainer model is explicit; external collaborators and workstream claims are optional. WFA-001 still requires independent approving review as a merge-policy setting.

## Phase ledger

| Phase | Status |
|---|---|
| 0 — Repository governance | Blocked — owner-side GitHub settings and evidence outstanding |
| 1 — Specification | Complete per roadmap |
| 2 — Data layer | Complete per roadmap |
| 3 — Analytics | Complete per roadmap |
| 4 — Backend API | Complete per roadmap |
| 5 — Dashboard | Complete per roadmap |
| 6 — Testing/security/reliability | Complete — PR #86/#92/#93/#97/#99/#103 merged; WFA-033/WFA-003/WFA-035/WFA-047/WFA-048/WFA-050 closed |
| 7 — GitHub release readiness | Project-lead approved; WFA-001 administrative gate pending |
| 8 — AWS account/cost readiness | Deferred until Phase 7 approval |
| 9 — Concrete infrastructure resources | Deferred |
| 10 — Deployment | Deferred |
| 11 — Production verification/release | Deferred |

## Follow-up findings

1. Complete WFA-001 in GitHub settings and attach evidence.
2. Review and merge Phase 6 PRs bottom-up; do not merge a dependent PR while WFA-001 remains open.
3. Create a scoped follow-up for the plan workflow's fork guard and job-level OIDC permission boundary before enabling the plan role.
4. Reconcile the Phase 6 checklist language naming all five resource-backed handlers, all Terraform modules and smoke artefacts against the canonical backlog, which assigns WFA-025/concrete modules to Phase 9 and smoke/game-day tasks to Phase 11. Do not pull resource implementation forward.
5. Correct `docs/11-runbook.md` invocation `make seed ENV=dev`: the Makefile's `seed` target is local-only (`python data/seed.py --dry-run`) and does not accept an environment argument. The runbook has not been tested against a deployed environment.
6. Reconcile `docs/12-definition-of-done.md` wording `Billing shows $0` with the accepted charter/guardrails: $0 is a target conditional on eligibility, not a guarantee.

## Final disposition

**Phase 7: NOT APPROVED — BLOCKED.** This audit is evidence, not approval. Phase 7 remains blocked until WFA-001 is evidenced, Phase 6 pull requests are reviewed and merged, scope inconsistencies are resolved, and the project lead explicitly approves the release-readiness report. AWS account setup, Terraform resource implementation, deployment and production verification remain later phases.
