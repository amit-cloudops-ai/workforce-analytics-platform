# 12. Definition of done (the finish line)

The project is finished when every production acceptance item below is ticked on **prod** with evidence (link, screenshot or command output) in the final PR/release notes. GitHub-first Phase 7 approval does not itself satisfy production acceptance.

## Functional
- [x] HTTPS URL opens a login page; login works with a `HR_Admin` user
- [x] Login works with a `Leadership` user
- [x] A Cognito user in **no** group is denied (UI message + API 403)
- [x] Headcount chart: hires vs departures per department, 12 months
- [x] Leave utilisation chart: current month vs 3-month average per department
- [x] Recruitment funnel chart with 5 ordered stages
- [x] Risk distribution chart (low/medium/high)
- [x] Attrition table: top 10, sortable columns, contributing factors visible
- [x] Org chart tab: interactive, expand/collapse, search, handles the whole tree
- [x] System health widget shows API request counts and Lambda errors
- [x] 4+ distinct chart types are on screen (e.g. grouped bar, horizontal bar, funnel, doughnut)

## Data and pipeline
- [x] Seed script creates ~80 active employees, deterministic (same checksum twice)
- [ ] EventBridge runs the aggregator daily; last success visible in health widget
- [x] Aggregator re-run produces identical results (idempotent)
- [x] Golden test green

## Engineering quality
- [x] Everything created by Terraform; `terraform plan` on prod shows no changes after deploy
- [x] CI green on `main`: `verify`, `terraform`, `secrets`, `security-policy`, `frontend-accessibility` and `deploy-workflow-security` (PR-title validation runs on pull requests)
- [x] Dev auto-deploys on merge; prod deploys only from a `v*` tag with manual project-lead approval in the `prod` environment
- [x] No long-lived AWS keys anywhere; deploys via OIDC
- [ ] IAM roles reviewed for least privilege; no wildcard resources without justification
- [x] Smoke test passes on prod

## Operations
- [x] Alarms (aggregator, Lambda errors, API 5xx) exist and were proven in a game day
- [x] AWS Budget alerts configured; actual spend is reviewed and remains within the project lead-approved budget. **$0 spend is a target while eligibility and allowances permit, not a guarantee.** Any nonzero charge is reviewed and explained.
- [ ] Runbook is complete and its operational procedures are exercised in the Phase 11 game day

## Documentation deliverables
- [x] Attrition formula documented with inputs, weights, thresholds (`docs/04-scoring.md`)
- [x] Architecture diagram (README + `docs/02-architecture.md` + exported image in `docs/img/`)
- [x] Seed script documented (`data/README.md`)
- [x] README has live demo link, screenshots, and the limitations statement
- [x] Demo script written (`docs/DEMO.md`)

## Evidence for v1.0.0 (2026-12-08)

| Items | Evidence |
|---|---|
| Sign-in and access control | Browser test on prod: HR_Admin and Leadership get 200 on all six routes; a user with no group sees "Access not available" and gets 403 |
| Charts, table, org chart | Browser test on prod with no console errors: column sort, search, expand (80 people) and collapse |
| Health widget | Renders on prod with the last aggregation run; request and error counts were observed with traffic on dev |
| Seed and idempotency | Two dry runs give the same checksum; a repeat aggregation on dev gave identical data; golden test in `make verify` |
| Terraform and CI | `terraform plan` on prod from `v1.0.0`: no changes; `main` CI green |
| Release path | Deploy run [47997147858](https://github.com/amit-cloudops-ai/workforce-analytics-platform/actions/runs/47997147858) from tag `v1.0.0`, approved by the project lead |
| Smoke test | `scripts/smoke.sh prod` passes (prod runs the anonymous checks; signed-in checks done in the browser) |
| Alarms | Seven alarms exist on prod; detection was proven on **dev** ([game day](GAMEDAY.md)), not repeated on prod |
| Spend | Budget `wfa-monthly-15usd`: $0.00 actual |

**Still open**

- Daily schedule on prod: enabled, first run due 19:30 UTC on 2026-12-08 (it has run on its own on dev).
- IAM least-privilege review: for the project lead.
- Runbook: recovery steps exercised on dev only, and rollback by redeploying an earlier tag was not exercised.
