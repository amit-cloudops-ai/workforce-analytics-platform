# Backlog

Source of truth for planned work. `scripts/create_github_issues.py` turns this into GitHub milestones, labels and issues (one task = one PR).

Workstreams: **A** Platform & SRE · **B** Data & Aggregation · **C** API & Frontend · **ALL** shared.

> M1–M4 below are the original planning work packages, not the numbered SDLC phases. The authoritative execution order is `docs/06-sdlc-roadmap.md`; AWS-specific issues are assigned to Phase 8 or Phases 9–11 milestones and must not be pulled forward by the work-package grouping.

## M1 Foundation & Design (Wk1)

| ID | WS | Title | Depends on |
|---|---|---|---|
| WFA-001 | A | Repository governance: branch rules, environments and security settings | - |
| WFA-002 | A | AWS account and cost readiness (Phase 8 — deferred) | WFA-001, WFA-035 (Phase 7 approval is a separate gate) |
| WFA-003 | A | Terraform skeleton: local validation only, no AWS resources | WFA-001, WFA-041 |
| WFA-004 | A | Deploy workflow works end to end for dev (empty stack) | WFA-002, WFA-003, WFA-035 |
| WFA-005 | B | Validate and finalise data model with fixtures and schemas | - |
| WFA-006 | C | Mock API responses from the OpenAPI contract | - |
| WFA-007 | C | UI design direction selected: Executive Signal (light-only) | - |
| WFA-041 | ALL | Resolve contract ambiguities before v1 specification freeze | WFA-005, WFA-006, WFA-007 |

## M2 Data & Compute (Wk2)

| ID | WS | Title | Depends on |
|---|---|---|---|
| WFA-008 | A | Terraform module `data`: five DynamoDB tables | WFA-002, WFA-003, WFA-005 |
| WFA-009 | B | Deterministic seed script (local/moto only) | WFA-005 |
| WFA-010 | B | Seed validation tests | WFA-009 |
| WFA-011 | B | Aggregator: headcount, hires, departures | WFA-005 |
| WFA-012 | B | Aggregator: leave utilisation and 3-month average | WFA-005 |
| WFA-013 | B | Aggregator: recruitment funnel | WFA-005 |
| WFA-014 | B | Attrition risk scoring module | WFA-005 |
| WFA-015 | B | Aggregator handler: orchestration, idempotent writes, EMF metrics, 12-month backfill | WFA-011, WFA-012, WFA-013, WFA-014 |
| WFA-016 | B | Golden-file test | WFA-009, WFA-015 |
| WFA-017 | A | Terraform module `compute`: aggregator Lambda + daily schedule | WFA-008, WFA-015 |

## M3 API, Auth & Frontend (Wk3)

| ID | WS | Title | Depends on |
|---|---|---|---|
| WFA-018 | A | Terraform module `auth`: Cognito | WFA-002, WFA-003 |
| WFA-019 | C | Shared Lambda library: auth, responses, errors, CORS | WFA-006 |
| WFA-020 | C | API Lambda: `api_metrics` (headcount, leave, funnel, system health) | WFA-015, WFA-019 |
| WFA-021 | C | API Lambda: `api_attrition` (top 10) | WFA-015, WFA-019 |
| WFA-022 | C | API Lambda: `api_org` (recursive org tree) | WFA-005, WFA-019 |
| WFA-023 | A | Terraform module `api`: HTTP API, JWT authorizer, routes | WFA-017, WFA-018, WFA-020, WFA-021, WFA-022, WFA-025 |
| WFA-024 | C | Contract test suite for all endpoints | WFA-020, WFA-021, WFA-022 |
| WFA-025 | A | health_snapshot Lambda + 15-minute schedule | WFA-008, WFA-015 |
| WFA-026 | C | SPA shell: login (PKCE), tabs, config, API client | WFA-006, WFA-007, WFA-018 |
| WFA-027 | C | Charts: headcount trend and leave utilisation | WFA-026 |
| WFA-028 | C | Charts: recruitment funnel and risk distribution | WFA-026 |
| WFA-029 | C | Attrition table with sortable columns and factor breakdown | WFA-026 |
| WFA-030 | C | Org chart tab (D3) | WFA-026 |
| WFA-031 | C | System health widget | WFA-026, WFA-020 |
| WFA-032 | A | Terraform module `frontend`: private S3 + CloudFront (OAC) | WFA-002, WFA-003 |


**Phase 5 frontend delivery: COMPLETE on `main`.** WFA-026 through WFA-031 are merged in PRs #78–#83. The SPA, Cognito PKCE client path, six API views, charts, sortable attrition review, D3 organisation chart and guarded system-health widget are implemented. WFA-018 (Cognito infrastructure), WFA-023 (API Gateway Terraform) and WFA-032 (S3/CloudFront hosting) remain infrastructure work and are not prerequisites for mock-mode frontend development; live sign-in/hosting smoke tests remain deferred until those dependencies are configured. WFA-033 is the next Phase 6 accessibility/responsive audit and remains open.

## M4 Operate, Harden & Release (Wk4)

| ID | WS | Title | Depends on |
|---|---|---|---|
| WFA-033 | ALL | Accessibility and responsive pass | WFA-027, WFA-028, WFA-029, WFA-030, WFA-031 |
| WFA-034 | A | Terraform module `monitoring`: alarms, SNS, budgets visibility | WFA-017, WFA-023 |
| WFA-035 | A | Security baseline: least-privilege policy design and IaC scans | WFA-003, WFA-041 |
| WFA-036 | A | Game day on dev | WFA-034 |
| WFA-037 | A | Smoke test script | WFA-023, WFA-032 |
| WFA-038 | A | Production release v1.0.0 | WFA-035, WFA-036, WFA-037, WFA-033, WFA-039 |
| WFA-039 | ALL | Final architecture diagram, README polish, screenshots | WFA-033 |
| WFA-040 | ALL | Demo script and project write-up | WFA-039 |

---

# Issue details

## WFA-001: Repository governance: ruleset, collaborators, environments and security settings

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 0 — Repository Audit and Governance · **Depends on:** -

**Goal:** Make `main` safe through an active branch ruleset, at least one independent approving review, required checks, collaborator permissions, GitHub environments and repository security settings. CODEOWNERS remains advisory until workstream owners explicitly claim their areas; do not require Code Owner review while the project lead is the only configured owner.

AWS role ARNs and `AWS_ROLE_ARN_*` Actions variables are excluded from WFA-001. They belong to WFA-002 after the Phase 7 release-readiness gate and after the corresponding OIDC roles exist.

**Allowed paths (touch nothing else):**
- `(GitHub settings only, no code)`
- `docs/09-bootstrap-console-guide.md (evidence checklist)`

**Acceptance criteria:**
- [ ] Active ruleset `protect-main` requires PRs, at least one approving review from someone other than the author, required CI checks and conversation resolution; blocks force pushes/deletions
- [ ] CODEOWNERS is reviewed after workstream claims; enable Code Owner review only when independent workstream owners are assigned
- [ ] `sush-kush` and `dggk78` have Write access
- [ ] Environments `dev` and `prod` exist; `prod` requires an independent reviewer, prevents self-review where supported, and permits only `v*` tags
- [ ] Secret scanning and push protection are enabled
- [ ] Evidence screenshots are attached to the governance PR

## WFA-002: AWS account and cost readiness (Phase 8 — deferred)

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 8 — AWS Account and Cost Readiness · **Depends on:** WFA-001 and WFA-035. Phase 7 release-readiness approval is a separate mandatory gate before WFA-002 execution.

**Goal:** After the GitHub-first release-readiness gate passes and WFA-035 is complete, prepare the AWS account for a controlled, cost-verified deployment using the reviewed custom least-privilege OIDC policies. This is not a Phase 0 or Phase 1 task.

**Allowed paths (touch nothing else):**
- `(AWS Console only, after Phase 7 approval)`
- `docs/09-bootstrap-console-guide.md (record evidence)`

**Acceptance criteria:**
- [ ] Account plan, credits, expiry, region eligibility and current service pricing recorded
- [ ] Root/admin MFA and least-privilege admin access configured
- [ ] Actual/forecast budget alerts and zero-spend alert configured where available; budgets are alerts, not hard caps
- [ ] Terraform state bucket created with versioning, encryption and public access blocked
- [ ] GitHub OIDC provider and dev/prod/plan roles created with exact repository/environment `sub` conditions and custom least-privilege policies from WFA-035, sufficient for Phase 9 deployment
- [ ] No `AdministratorAccess` or AWS-managed `ReadOnlyAccess` is attached to GitHub OIDC roles
- [ ] Actions variables `AWS_ROLE_ARN_DEV/PROD/PLAN` set only after the corresponding roles exist
- [ ] No application infrastructure is deployed until the separate Phase 9 plan/review gate

## WFA-003: Terraform skeleton — local validation only, no AWS resources

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 6 — Full Testing, Security and Reliability · **Depends on:** WFA-001 and WFA-041

**Goal:** Prepare dev/prod Terraform root configurations, module interfaces, shared tags and documented S3 backend configuration for static validation in CI. This work creates no AWS resources and does not initialise or access the remote backend.

**Allowed paths (touch nothing else):**
- `infra/envs/dev/**`
- `infra/envs/prod/**`
- `infra/modules/**`

**Acceptance criteria:**
- [ ] `terraform fmt -check` and `terraform validate` pass for dev and prod using `terraform init -backend=false`
- [ ] S3 backend blocks document `use_lockfile` and dev/prod state keys; remote backend initialization is not attempted
- [ ] Default tags Project/Env/ManagedBy are declared
- [ ] Root outputs match the `docs/02-architecture.md` outputs contract
- [ ] No AWS credentials, state bucket, provider API calls, plan/apply or resource creation are required

## WFA-004: Deploy workflow works end to end for dev (empty stack)

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 10 — CI/CD and Controlled Deployment · **Depends on:** WFA-002, WFA-003 and WFA-035

**Goal:** After Phase 7 approval and WFA-002 account/OIDC readiness, prove a controlled dev workflow using GitHub OIDC. This is the first point at which the workflow may access AWS.

**Allowed paths (touch nothing else):**
- `.github/workflows/deploy.yml`
- `.github/workflows/plan.yml`

**Acceptance criteria:**
- [ ] Merge to main triggers deploy to dev using OIDC (no keys)
- [ ] Plan and apply logs visible; prod path blocked unless tag `v*`
- [ ] PR plan summary visible on a test PR touching infra
- [ ] Screenshots/log links in PR

## WFA-005: Validate and finalise data model with fixtures and schemas

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 1 — Product Specification and Architecture Freeze · **Depends on:** -

**Goal:** Turn doc 03 into machine-checkable JSON Schemas and tiny fixtures that tests can use.

**Allowed paths (touch nothing else):**
- `data/schemas/**`
- `data/fixtures/**`
- `tests/unit/test_data_model.py`

**Acceptance criteria:**
- [ ] JSON Schema per table item (employees, leave_records, recruitment_events, analytics, attrition_risk)
- [ ] Fixture with 12 employees covering root, orphan, terminated, new joiner, cycle (invalid) cases
- [ ] Tests validate fixtures against schemas
- [ ] No change to doc 03 (if a gap is found, open an issue, do not edit the contract)

## WFA-006: Mock API responses from the OpenAPI contract

**Workstream:** C (API & Frontend) · **Milestone:** Phase 1 — Product Specification and Architecture Freeze · **Depends on:** -

**Goal:** Create `frontend/mock/*.json` for all six endpoints so the UI can be built before the API exists.

**Allowed paths (touch nothing else):**
- `frontend/mock/**`
- `tests/contract/test_mock_matches_openapi.py`

**Acceptance criteria:**
- [ ] One JSON file per endpoint, realistic values for 8 departments and 12 months
- [ ] Contract test validates every mock against `docs/openapi.yaml` schemas
- [ ] Org-tree mock has 3+ levels and at least one warning example

## WFA-007: UI design direction selected: Executive Signal (light-only)

**Workstream:** C (API & Frontend) · **Milestone:** Phase 1 — Product Specification and Architecture Freeze · **Depends on:** -

**Goal:** Propose 2-3 visual directions (palette, typography, layout, light/dark) for the dashboard. No production UI yet.

**Allowed paths (touch nothing else):**
- `docs/ui-design-direction.md`
- `docs/img/ui-*.png (optional sketches)`

**Acceptance criteria:**
- [ ] Project lead selected Direction A — Executive Signal; palette, typography, layout and chart styling are recorded in `docs/ui-design-direction.md`
- [ ] Light theme only; no green brand accent; Manrope + IBM Plex Mono; WCAG AA contrast requirements documented
- [ ] Design tokens and chart status semantics are specified, including accessible non-colour labels
- [ ] No production UI implementation is included in WFA-007; WFA-026+ proceeds only after the design PR is reviewed and merged

## WFA-008: Terraform module `data`: five DynamoDB tables

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-002, WFA-003 and WFA-005

**Goal:** Create `employees`, `leave_records`, `recruitment_events`, `analytics` (with TTL on `ttl`), `attrition_risk` exactly as doc 03.

**Allowed paths (touch nothing else):**
- `infra/modules/data/**`
- `infra/envs/*/main.tf (module call only)`

**Acceptance criteria:**
- [ ] Keys and types match doc 03
- [ ] Provisioned capacity matches the budget table (23/23 total), no GSI, no PITR
- [ ] TTL enabled on analytics `ttl`
- [ ] Outputs: table names/ARNs for compute and api modules
- [ ] `terraform plan` on dev shows only creates

## WFA-009: Deterministic seed script (local/moto only)

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 2 — Data Layer and Data Quality · **Depends on:** WFA-005

**Goal:** Generate a deterministic, realistic synthetic workforce dataset locally and validate it with moto. Real AWS table writes are deferred until the infrastructure and account gates are complete.

**Allowed paths (touch nothing else):**
- `data/seed.py`
- `data/README.md`
- `data/names.py (if needed)`

**Acceptance criteria:**
- [ ] 80 active employees with department distribution from doc 03 + ~14 terminated in last 12 months
- [ ] Hierarchy: 1 root, depth <= 6, no cycles, managers valid
- [ ] Leave records never span months; performance scores 1-5 plausible
- [ ] Recruitment: ~25 candidates/month for 12 months
- [ ] Uses batch writes with exponential backoff; idempotent (second run changes nothing)
- [ ] `--dry-run` prints counts and a dataset checksum; same checksum every run
- [ ] Runs against moto in tests; real dev-table smoke testing is deferred to the AWS infrastructure phase

## WFA-010: Seed validation tests

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 2 — Data Layer and Data Quality · **Depends on:** WFA-009

**Goal:** Prove the seeded dataset satisfies every rule in doc 03.

**Allowed paths (touch nothing else):**
- `tests/unit/test_seed.py`

**Acceptance criteria:**
- [ ] Asserts counts, department distribution, hierarchy integrity, no month-spanning leave
- [ ] Asserts deterministic checksum equals a pinned value
- [ ] Runs in `make verify` in under 30 s

## WFA-011: Aggregator: headcount, hires, departures

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 3 — Analytics and Intelligence Engine · **Depends on:** WFA-005

**Goal:** Pure functions + tests for monthly headcount/hires/departures per department and totals, last 12 months.

**Allowed paths (touch nothing else):**
- `services/aggregator/metrics_headcount.py`
- `tests/unit/test_metrics_headcount.py`

**Acceptance criteria:**
- [ ] Definitions exactly as doc 03
- [ ] Edge cases tested: hire and termination in same month, termination at month end, first/last month
- [ ] Returns `{metric_name: {month: value}}` structure used by the handler

## WFA-012: Aggregator: leave utilisation and 3-month average

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 3 — Analytics and Intelligence Engine · **Depends on:** WFA-005

**Goal:** Compute `leave_util_<dept>` and `leave_util_3mo_avg_<dept>` per doc 03.

**Allowed paths (touch nothing else):**
- `services/aggregator/metrics_leave.py`
- `tests/unit/test_metrics_leave.py`

**Acceptance criteria:**
- [ ] Formula exactly as doc 03 (2 days/month/employee, 1 decimal)
- [ ] 3-month average uses the 3 months before the month; handles months with <3 prior months
- [ ] Zero-headcount department/month handled without division error

## WFA-013: Aggregator: recruitment funnel

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 3 — Analytics and Intelligence Engine · **Depends on:** WFA-005

**Goal:** Compute `funnel_*` cohort counts per month.

**Allowed paths (touch nothing else):**
- `services/aggregator/metrics_funnel.py`
- `tests/unit/test_metrics_funnel.py`

**Acceptance criteria:**
- [ ] Counts are cohort-based and monotonic non-increasing across stages
- [ ] Months with no candidates return zeros for all five stages

## WFA-014: Attrition risk scoring module

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 3 — Analytics and Intelligence Engine · **Depends on:** WFA-005

**Goal:** Pure function implementing doc 04 exactly, with per-factor points.

**Allowed paths (touch nothing else):**
- `services/aggregator/risk.py`
- `tests/unit/test_risk.py`

**Acceptance criteria:**
- [ ] Weights 0.40/0.35/0.25, tenure lookup and bands exactly as doc 04
- [ ] Worked example in doc 04 reproduced (87.5 High)
- [ ] Boundary tests: 39.9/40.0, 64.9/65.0, tenure 5/6/11/12/23/24/35/36/59/60, new joiner proration
- [ ] Decimal rounding half-up; deterministic ranking and tie-break

## WFA-015: Aggregator handler: orchestration, idempotent writes, EMF metrics, 12-month backfill

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 3 — Analytics and Intelligence Engine · **Depends on:** WFA-011, WFA-012, WFA-013, WFA-014

**Goal:** `handler.lambda_handler` reads source tables, calls metric modules, writes `analytics` and `attrition_risk` (PutItem overwrite), emits EMF metrics.

**Allowed paths (touch nothing else):**
- `services/aggregator/handler.py`
- `services/aggregator/io.py`
- `tests/unit/test_aggregator_handler.py`

**Acceptance criteria:**
- [ ] Accepts `{}` and `{"as_of":"YYYY-MM-DD"}`
- [ ] Writes every metric name in doc 03 for 12 months, plus risk rows and `risk_band_*`
- [ ] Running twice yields identical tables (moto test)
- [ ] Throttling handled with retries; fails loudly (exception) if write ultimately fails
- [ ] Emits `EmployeesProcessed`, `MetricsWritten`, `AggregatorSuccess` via EMF; no PutMetricData calls
- [ ] On success writes one `sys_aggregator_last_success` row (date = run timestamp, value = epoch seconds, ttl +7 days)

## WFA-016: Golden-file test

**Workstream:** B (Data & Aggregation) · **Milestone:** Phase 3 — Analytics and Intelligence Engine · **Depends on:** WFA-009, WFA-015

**Goal:** Pin aggregator output on seed data so accidental changes are caught.

**Allowed paths (touch nothing else):**
- `tests/golden/**`

**Acceptance criteria:**
- [ ] Test seeds moto with seed 42, runs aggregator with `as_of=2026-11-27`, compares to committed `expected_analytics.json` and `expected_risk.json`
- [ ] README explains how to regenerate and when that is allowed
- [ ] Intentional diff on a deliberate formula change is demonstrated in the PR

## WFA-017: Terraform module `compute`: aggregator Lambda + daily schedule

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-008, WFA-015

**Goal:** Deploy the aggregator with least-privilege IAM and EventBridge Scheduler (daily 01:00 IST).

**Allowed paths (touch nothing else):**
- `infra/modules/compute/**`
- `infra/envs/*/main.tf (module call only)`

**Acceptance criteria:**
- [ ] Function `wfa-<env>-aggregator`, python3.12, arm64, 512 MB, 120 s, zip from `build/aggregator.zip`
- [ ] IAM exactly as doc 02 table
- [ ] Log group retention 14 days
- [ ] Schedule enabled; manual test invoke succeeds in dev
- [ ] No wildcard resource ARNs

## WFA-018: Terraform module `auth`: Cognito

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-002 and WFA-003

**Goal:** User pool, groups `HR_Admin` and `Leadership`, public app client (auth code + PKCE, no secret), hosted UI domain.

**Allowed paths (touch nothing else):**
- `infra/modules/auth/**`
- `infra/envs/*/main.tf (module call only)`

**Acceptance criteria:**
- [ ] Pool `wfa-<env>-users`, email sign-in, no self sign-up
- [ ] Groups created; client callback/logout URLs use the CloudFront domain (and `http://localhost:8080` in dev only)
- [ ] Domain prefix `wfa-<env>-amit-cloudops`
- [ ] Outputs `cognito_user_pool_id`, `cognito_client_id`, `cognito_domain` per contract
- [ ] Stays on Lite/Essentials tier

## WFA-019: Shared Lambda library: auth, responses, errors, CORS

**Workstream:** C (API & Frontend) · **Milestone:** Phase 4 — Backend APIs and Application Authorisation · **Depends on:** WFA-006

**Goal:** `services/shared` used by every API Lambda.

**Allowed paths (touch nothing else):**
- `services/shared/**`
- `tests/unit/test_shared.py`

**Acceptance criteria:**
- [x] `require_group(event)` allows only `HR_Admin`/`Leadership`, returns 403 JSON error otherwise, 401 if claims missing
- [x] `ok(body)` and `error(code, msg, status)` produce the exact shapes from OpenAPI incl. CORS headers
- [x] Decimal-safe JSON serialisation
- [x] Fully unit-tested

## WFA-020: API Lambda: `api_metrics` (headcount, leave, funnel, system health)

**Workstream:** C (API & Frontend) · **Milestone:** Phase 4 — Backend APIs and Application Authorisation · **Depends on:** WFA-015, WFA-019

**Goal:** Serve `/metrics/headcount`, `/metrics/leave`, `/metrics/funnel` and `/system/health` from the analytics table (health reads the `sys_*` rows written by WFA-025).

**Allowed paths (touch nothing else):**
- `services/api_metrics/**`
- `tests/contract/test_api_metrics.py`

**Acceptance criteria:**
- [x] Responses validate against OpenAPI schemas
- [x] Months ascending; arrays aligned; missing data yields zeros not errors
- [x] `months` and `month` query params validated (400 on bad input; add to OpenAPI only via lead)
- [x] `/system/health` returns series for the last 60 min and aggregator status (ok if last success < 26 h, stale otherwise, unknown if never)
- [x] Handler uses only `Query` on analytics

## WFA-021: API Lambda: `api_attrition` (top 10)

**Workstream:** C (API & Frontend) · **Milestone:** Phase 4 — Backend APIs and Application Authorisation · **Depends on:** WFA-015, WFA-019

**Goal:** Serve `/attrition/top10` from `attrition_risk` and `analytics` distribution.

**Allowed paths (touch nothing else):**
- `services/api_attrition/**`
- `tests/contract/test_api_attrition.py`

**Acceptance criteria:**
- [x] Exactly 10 (or fewer if fewer active) sorted by score desc, tie-break employee_id asc
- [x] Each row has 3 factors with raw input and weighted points
- [x] Distribution counts match `risk_band_*`
- [x] Validates against OpenAPI

## WFA-022: API Lambda: `api_org` (recursive org tree)

**Workstream:** C (API & Frontend) · **Milestone:** Phase 4 — Backend APIs and Application Authorisation · **Depends on:** WFA-005, WFA-019

**Goal:** Build nested tree from `manager_id` with recursion.

**Allowed paths (touch nothing else):**
- `services/api_org/**`
- `tests/unit/test_org_tree.py`
- `tests/contract/test_api_org.py`

**Acceptance criteria:**
- [x] Single root; children sorted by name
- [x] Cycle detected and broken with a warning; orphans attached to root with a warning; maximum depth 6 (root depth 0) enforced with a warning
- [x] Only ACTIVE employees included
- [x] Validates against OpenAPI; tested with fixtures from WFA-005

## WFA-023: Terraform module `api`: HTTP API, JWT authorizer, routes

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-017, WFA-018, WFA-020, WFA-021, WFA-022, WFA-025

**Goal:** Wire the three API Lambdas and the health route to API Gateway with Cognito JWT authorizer.

**Allowed paths (touch nothing else):**
- `infra/modules/api/**`
- `infra/envs/*/main.tf (module call only)`

**Acceptance criteria:**
- [ ] All 6 routes from OpenAPI exist, `GET` only, JWT authorizer on all
- [ ] CORS allows only the CloudFront origin (plus localhost in dev)
- [ ] Throttling burst 20 / rate 10; access logs retention 14 days
- [ ] Lambda IAM per doc 02; output `api_url`
- [ ] No-token request returns 401

## WFA-024: Contract test suite for all endpoints

**Workstream:** C (API & Frontend) · **Milestone:** Phase 4 — Backend APIs and Application Authorisation · **Depends on:** WFA-020, WFA-021, WFA-022

**Goal:** One suite that exercises every API handler and validates against OpenAPI, including auth failures.

**Allowed paths (touch nothing else):**
- `tests/contract/**`

**Acceptance criteria:**
- [x] Every route: 200 shape valid, 401 without claims, 403 without group
- [x] Suite fails if a route is added to OpenAPI without a test
- [x] Runs in `make verify`

## WFA-025: health_snapshot Lambda + 15-minute schedule

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-008, WFA-015

**Goal:** Every 15 min read last 60 min of API Gateway and Lambda metrics and store `sys_*` rows in `analytics` (served to the UI by `api_metrics`, see WFA-020).

**Allowed paths (touch nothing else):**
- `services/health_snapshot/**`
- `infra/modules/monitoring/** (schedule + IAM only)`
- `tests/unit/test_health_snapshot.py`

**Acceptance criteria:**
- [ ] Writes `sys_api_requests`, `sys_api_5xx`, `sys_lambda_errors`, `sys_lambda_invocations` with TTL 7 days
- [ ] Uses `GetMetricData` once per run (batched)
- [ ] IAM: GetMetricData + PutItem on analytics only

## WFA-026: SPA shell: login (PKCE), tabs, config, API client

**Workstream:** C (API & Frontend) · **Milestone:** Phase 5 — Frontend and Dashboard · **Depends on:** WFA-006, WFA-007, WFA-018

**Goal:** App shell with Cognito Hosted UI login, token handling, route guard, tab navigation, loading/error states, mock mode.

**Allowed paths (touch nothing else):**
- `frontend/index.html`
- `frontend/css/**`
- `frontend/js/**`

**Acceptance criteria:**
- [x] Follows the approved design direction (WFA-007)
- [x] Loads `config.json`; `?mock=1` uses `frontend/mock`
- [x] PKCE auth-code flow, tokens kept in memory/sessionStorage, logout works
- [x] Denied screen for users without group
- [x] Chart.js and D3 from CDN pinned with SRI hashes


**Completion evidence:** PR #78 merged as `02b0e2c`. Executive Signal SPA shell, config loader, `?mock=1` fixture mode, Cognito Hosted UI authorization-code + PKCE S256, state validation, sessionStorage token lifecycle/refresh/logout, HR_Admin/Leadership gate, and pinned Chart.js/D3 CDN scripts with SRI. CI run `47611393959` passed. Live Hosted UI smoke test remains dependent on WFA-018 Cognito configuration; no AWS resources were created.
## WFA-027: Charts: headcount trend and leave utilisation

**Workstream:** C (API & Frontend) · **Milestone:** Phase 5 — Frontend and Dashboard · **Depends on:** WFA-026

**Goal:** Grouped bar (hires vs departures) and horizontal bar (current vs 3-month avg).

**Allowed paths (touch nothing else):**
- `frontend/js/charts/headcount.js`
- `frontend/js/charts/leave.js`
- `frontend/css/**`

**Acceptance criteria:**
- [x] Department filter for headcount chart
- [x] Both charts keyboard/tooltips accessible, colour-blind-safe
- [x] Work in mock mode and live mode


**Completion evidence:** PR #79 merged as `c855257`. Department-filtered grouped hires/departures chart and horizontal current-vs-three-month leave utilisation chart, with Chart.js tooltips, accessible data tables, responsive sizing and reduced-motion support. CI run `47611598463` passed.
## WFA-028: Charts: recruitment funnel and risk distribution

**Workstream:** C (API & Frontend) · **Milestone:** Phase 5 — Frontend and Dashboard · **Depends on:** WFA-026

**Goal:** Funnel (horizontal stages with conversion %) and doughnut (low/medium/high).

**Allowed paths (touch nothing else):**
- `frontend/js/charts/funnel.js`
- `frontend/js/charts/risk.js`

**Acceptance criteria:**
- [x] Funnel shows 5 ordered stages with counts and conversion
- [x] Doughnut uses thresholds from API response
- [x] Empty-state handling


**Completion evidence:** PR #80 merged as `cec4ae4`. Five ordered recruitment stages with counts/conversion and low/medium/high risk doughnut using API-provided thresholds, plus accessible data tables and empty/error states. CI run `47611731471` passed.
## WFA-029: Attrition table with sortable columns and factor breakdown

**Workstream:** C (API & Frontend) · **Milestone:** Phase 5 — Frontend and Dashboard · **Depends on:** WFA-026

**Goal:** Top-10 table; click headers to sort; expandable factor details.

**Allowed paths (touch nothing else):**
- `frontend/js/attrition-table.js`

**Acceptance criteria:**
- [x] Sortable by rank, name, department, score, band (asc/desc, indicated visually)
- [x] Contributing factors visible per row (inputs and weighted points)
- [x] Band shown with text + colour (not colour only)
- [x] Keyboard accessible


**Completion evidence:** PR #81 merged as `7a38942`. Sortable rank/name/department/score/band columns in both directions, expandable factor inputs and weighted points, text-plus-colour risk labels, and keyboard-operable table controls. CI run `47612050958` passed.
## WFA-030: Org chart tab (D3)

**Workstream:** C (API & Frontend) · **Milestone:** Phase 5 — Frontend and Dashboard · **Depends on:** WFA-026

**Goal:** Interactive tree in its own tab.

**Allowed paths (touch nothing else):**
- `frontend/js/org-chart.js`

**Acceptance criteria:**
- [x] Expand/collapse nodes, zoom/pan, search by name highlights and focuses node
- [x] Renders all ~80 active employees smoothly
- [x] Shows API warnings if present
- [x] Works in mock and live modes


**Completion evidence:** PR #82 merged as `1477a67`. D3 hierarchy with node expand/collapse, expand/collapse all, zoom in/out, pan/reset, name/ID search with ancestor expansion/highlight/focus, and API warning display. CI run `47612333336` passed.
## WFA-031: System health widget

**Workstream:** C (API & Frontend) · **Milestone:** Phase 5 — Frontend and Dashboard · **Depends on:** WFA-026, WFA-020

**Goal:** Small panel showing API requests, 5xx, Lambda errors (last 60 min) and aggregator status.

**Allowed paths (touch nothing else):**
- `frontend/js/health-widget.js`

**Acceptance criteria:**
- [x] Sparkline or small chart + totals
- [x] Aggregator status badge (ok/stale/unknown) with last success time
- [x] Auto-refreshes every 60 s without piling up requests


**Completion evidence:** PR #83 merged as `c79d0ad`. 60-minute API request/5xx/Lambda-error totals and SVG sparklines, aggregator ok/stale/unknown badge and last-success time. A single guarded 60-second interval runs only on Overview and prevents overlapping refreshes. CI run `47612471300` passed.
## WFA-032: Terraform module `frontend`: private S3 + CloudFront (OAC)

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-002 and WFA-003

**Goal:** Host the SPA securely over HTTPS.

**Allowed paths (touch nothing else):**
- `infra/modules/frontend/**`
- `infra/envs/*/main.tf (module call only)`

**Acceptance criteria:**
- [ ] Bucket private with Block Public Access; only CloudFront OAC can read
- [ ] HTTP redirects to HTTPS, TLS 1.2+, SPA fallback to index.html for 403/404
- [ ] Response headers policy (HSTS, nosniff, frame deny, referrer policy, CSP allowing self, pinned CDNs, API and Cognito origins)
- [ ] Outputs `frontend_bucket`, `cloudfront_distribution_id`, `cloudfront_domain`
- [ ] Deploy workflow publishes `config.json` and syncs `frontend/`

## WFA-033: Accessibility and responsive pass

**Workstream:** ALL (Shared) · **Milestone:** Phase 6 — Full Testing, Security and Reliability · **Depends on:** WFA-027, WFA-028, WFA-029, WFA-030, WFA-031

**Goal:** Make the dashboard usable on phone and keyboard.

**Allowed paths (touch nothing else):**
- `frontend/**`

**Acceptance criteria:**
- [ ] Usable at 360 px width; tables scroll inside containers
- [ ] All interactive elements reachable by keyboard with visible focus
- [ ] Contrast meets WCAG AA; no information by colour alone
- [ ] Lighthouse accessibility score recorded in PR

## WFA-034: Terraform module `monitoring`: alarms, SNS, budgets visibility

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 9 — AWS Infrastructure as Code · **Depends on:** WFA-017, WFA-023

**Goal:** Alarms for aggregator no-success 26 h, Lambda errors, API 5xx, with SNS email.

**Allowed paths (touch nothing else):**
- `infra/modules/monitoring/**`
- `docs/11-runbook.md`

**Acceptance criteria:**
- [ ] Alarms exist per doc 02 SLO table; <= 10 alarms total
- [ ] SNS topic `wfa-<env>-alerts`; output `sns_alert_topic_arn`
- [ ] Runbook alert table verified against real alarm names

## WFA-035: Security hardening: tighten IAM, scan IaC

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 6 — Full Testing, Security and Reliability · **Depends on:** WFA-003 and WFA-041

**Goal:** Before AWS account bootstrap, define and statically validate least-privilege policies for GitHub OIDC plan/dev/prod roles and planned Lambda roles, and enable continuous IaC scanning. No AWS resources are created in this work item.

**Allowed paths (touch nothing else):**
- `.github/workflows/ci.yml`
- `infra/policies/**`
- `docs/09-bootstrap-console-guide.md`
- `docs/adr/**`
- `tests/security/**`

**Acceptance criteria:**
- [ ] Custom GitHub OIDC plan/dev/prod policies are defined under `infra/policies` and reviewed before WFA-002
- [ ] Policies are limited to the AWS services and WFA project resources in `docs/02-architecture.md`; no `AdministratorAccess` or AWS-managed `ReadOnlyAccess`
- [ ] `iam:PassRole` is restricted to named WFA Lambda execution roles; resource wildcard permissions require action-specific justification and conditions
- [ ] S3 state and lockfile access is scoped to the correct environment key; the plan role cannot write application resources
- [ ] Gitleaks plus Checkov or tfsec run in CI; critical/high findings are fixed or have a documented approved exception
- [ ] Static policy validation and `terraform validate` pass without AWS credentials or resource creation
- [ ] ADR records the final least-privilege role and policy design

## WFA-036: Game day on dev

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 11 — Production Verification and Release · **Depends on:** WFA-034

**Goal:** Break things on purpose and prove detection and recovery.

**Allowed paths (touch nothing else):**
- `docs/11-runbook.md`
- `docs/GAMEDAY.md`

**Acceptance criteria:**
- [ ] Scenarios run: aggregator fails, API 5xx, expired/invalid token, DynamoDB throttling, bad deploy rollback
- [ ] Each scenario: alarm fired (screenshot), time to detect, fix, runbook updated
- [ ] Gaps turned into issues

## WFA-037: Smoke test script

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 11 — Production Verification and Release · **Depends on:** WFA-023, WFA-032

**Goal:** `scripts/smoke.sh <env>` verifies a deployed environment end to end.

**Allowed paths (touch nothing else):**
- `scripts/smoke.sh`
- `docs/10-testing-strategy.md`

**Acceptance criteria:**
- [ ] Checks: SPA 200 over HTTPS, API 401 without token, 403 for no-group user, 200 on all 6 routes for HR_Admin user
- [ ] Exits non-zero on first failure with clear message
- [ ] Documented how to obtain test tokens (dev client only may enable USER_PASSWORD_AUTH; never prod)

## WFA-038: Production release v1.0.0

**Workstream:** A (Platform & SRE) · **Milestone:** Phase 11 — Production Verification and Release · **Depends on:** WFA-035, WFA-036, WFA-037, WFA-033, WFA-039

**Goal:** Tag, approve and deploy to prod; tick the Definition of Done.

**Allowed paths (touch nothing else):**
- `docs/12-definition-of-done.md`
- `CHANGELOG.md`

**Acceptance criteria:**
- [ ] All DoD items ticked with evidence
- [ ] Prod deployed from tag `v1.0.0` via approval
- [ ] Cognito users + SNS subscription configured on prod
- [ ] `terraform plan` on prod shows no drift after deploy
- [ ] Budget shows $0

## WFA-039: Final architecture diagram, README polish, screenshots

**Workstream:** ALL (Shared) · **Milestone:** Phase 11 — Production Verification and Release · **Depends on:** WFA-033

**Goal:** Export the diagram, add screenshots and live link, state limitations.

**Allowed paths (touch nothing else):**
- `README.md`
- `docs/02-architecture.md`
- `docs/img/**`

**Acceptance criteria:**
- [ ] Diagram image in `docs/img/`
- [ ] README has live demo link, 4+ screenshots, limitations statement from doc 04
- [ ] Repo About/topics set

## WFA-040: Demo script and project write-up

**Workstream:** ALL (Shared) · **Milestone:** Phase 11 — Production Verification and Release · **Depends on:** WFA-039

**Goal:** A 5-minute demo script and a short write-up for portfolio/LinkedIn.

**Allowed paths (touch nothing else):**
- `docs/DEMO.md`

**Acceptance criteria:**
- [ ] Step-by-step demo with expected screens
- [ ] Talking points: architecture, free-tier design, SRE practices, AI-assisted workflow with guardrails
- [ ] Each teammate's contribution described

## WFA-041: Resolve contract ambiguities before v1 specification freeze

**Workstream:** ALL · **Milestone:** Phase 1 — Product Specification and Architecture Freeze · **Depends on:** WFA-005, WFA-006, WFA-007

**Goal:** Resolve the contract ambiguities found during the Phase 1 review and record the v1 product/API/data decisions in an ADR. Documentation and contract changes only; no AWS resources.

**Allowed paths:**
- `docs/01-requirements.md`
- `docs/03-data-model.md`
- `docs/08-free-tier-guardrails.md`
- `docs/openapi.yaml`
- `docs/adr/0010-contract-clarifications.md`
- `docs/BACKLOG.md`
- `docs/backlog.json`
- `tests/contract/test_contract_constraints.py`

**Acceptance criteria:**
- [ ] Attrition top-10 means up to 10 active employees.
- [ ] Hierarchy depth is measured in manager edges: root depth 0; maximum depth 6.
- [ ] OpenAPI rejects invalid calendar months.
- [ ] Attrition factor array requires exactly one performance, one leave and one tenure factor.
- [ ] Cost is a target, not a guarantee; account eligibility, usage and current pricing are checked before AWS provisioning.
- [ ] V1 uses synthetic workforce data only; real employee data requires a documented privacy/security approval gate.
- [ ] Contract regression tests reject invalid months and duplicate/missing attrition factors.
- [ ] ADR and source-of-truth contracts are consistent.
- [ ] Backlog Markdown and JSON both include WFA-041.
- [ ] No AWS resource changes are included.
- [ ] All hard-banned services in `docs/08` remain unconditionally prohibited; no ADR or cost approval can authorize an exception.
