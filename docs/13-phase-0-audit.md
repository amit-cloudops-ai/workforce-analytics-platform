# Repository implementation audit — 2026-12-05

## Executive result

**Repository status: pre-production; Phase 3 complete.** The merged main branch now contains the deterministic synthetic data layer and the complete analytics/intelligence engine. Backend API handlers, frontend implementation, Terraform modules and production deployment remain incomplete. No verifiable production deployment or completed AWS application stack was found in the repository evidence reviewed.

The audit is a point-in-time snapshot. Open PRs are not merged implementation, PR descriptions are not independent test evidence, and a workflow configured to skip when AWS settings are absent is not proof of deployment.

## Full repository implementation audit

### Current main-branch inventory

Main now contains the completed synthetic data and analytics engine, but is not yet a complete functioning application:

- `services/aggregator/`: implemented headcount, leave, recruitment funnel, attrition scoring, DynamoDB IO and aggregation handler. The four remaining Lambda handlers (three API handlers and `health_snapshot`) plus shared runtime library are still absent; API service directories remain placeholders.
- `frontend/`: README placeholders exist, but there is no SPA entrypoint, JavaScript, CSS, login flow or dashboard implementation. The six OpenAPI-aligned mock payloads and their contract test are merged from PR #42.
- `infra/modules/`: module READMEs exist, but the data, compute, auth, API, frontend and monitoring Terraform resources are not implemented.
- `infra/envs/`: provider/version configuration exists. PR #54 adds only dev/prod root locals and output placeholders; it is deliberately draft and creates no resources.
- `data/`: schemas/fixtures and deterministic seed generator are merged (#1/#52). WFA-009 produces 94 synthetic employees, employment-bounded leave records and 300 recruitment events; WFA-010 tests are merged in #60, including schema validation, pinned checksum, bounded retry/backoff and moto idempotency.
- `tests/`: 86 tests pass on the Phase 3 golden PR, covering schemas, seed integrity, headcount, leave, funnel, risk scoring, aggregator moto/idempotency/retry/pagination and golden output fingerprints. API-handler, frontend and end-to-end product tests remain unimplemented.
- `scripts/`: verify and packaging scripts exist; the production smoke test `scripts/smoke.sh` does not.
- No AWS application stack or production deployment evidence was found.

### Cross-cutting engineering findings

1. **A green CI run currently proves scaffold quality, not product completeness.** `scripts/verify.sh` intentionally skips missing code/tests and `scripts/package.sh` exits successfully when it packages zero Lambda functions. Phase 6 must add explicit completeness assertions for all five handlers, required frontend assets, Terraform modules, golden tests and smoke-test artefacts before the Phase 7 release gate.
2. **The PR plan workflow needs a fork boundary before AWS access.** `.github/workflows/plan.yml` requests `id-token: write` for `pull_request` jobs and has no explicit same-repository-head guard. Before a plan role is configured, restrict the job to `github.event.pull_request.head.repo.full_name == github.repository` and verify the role trust policy cannot be assumed by fork PRs.
3. **Action references are not immutable.** CI/deploy/plan workflows currently use major-version tags such as `actions/checkout@v4`, while `AGENTS.md` requires exact pinning. Phase 6 must pin third-party actions to reviewed commit SHAs and add automated dependency/security scanning.
4. **The deploy workflow must not report a successful release without the product.** Main currently skips when the role/root is absent; PR #55 changes missing OIDC/Terraform prerequisites to hard failures. The frontend publish step still treats a missing `frontend/index.html` as success; make that a hard failure once Phase 10 is enabled.
5. **Cost and recovery language needs one consistent contract.** `docs/08-free-tier-guardrails.md` correctly says $0 is a target, not a guarantee, but the charter/Definition of Done still phrase $0 as a hard finish condition. The runbook says DynamoDB backups are intentionally absent, while the roadmap mentions backup/recovery. Reconcile these before Phase 7: verify budgets/actual spend and document reseed/redeploy plus versioned Terraform-state recovery; do not promise a $0 bill or introduce prohibited backups/PITR.
6. **The seed command integration was inconsistent.** The old Makefile passed unsupported `--env` to a local-only CLI. Merged PR #52 changes `make seed` to run `--dry-run`; the README command is aligned on main. PR #52 CI passed on the merged implementation.

These are release-readiness findings, not reasons to create AWS resources early. All must be resolved in GitHub/local CI before Phase 7 is approved.

## Repository and governance evidence

| Area | Verified state |
|---|---|
| Repository | Public; default branch main |
| Branch protection | All 13 currently listed branches (`main` plus 12 work branches) report `protected: false`; branch protection endpoint itself returns 403 to the connected integration |
| Original branches at audit start | main and wfa-005-data-model; both reported protected=false |
| Rulesets | Current repository rulesets endpoint returns an empty list; no active `protect-main` ruleset is visible |
| Delivery ownership | Single-maintainer execution; external collaboration is optional and not a phase gate |
| CODEOWNERS | All paths currently assigned to amit-cloudops-ai; this cannot satisfy a Code Owner review on project-lead-authored PRs |
| Workstream ownership | A, B and C owner cells are unclaimed; assignments are optional for the single-maintainer delivery plan |
| GitHub Issues | WFA-001 through WFA-040 are in the current canonical backlog; WFA-041 is issue #44 / merged PR #45 and is present in the canonical backlog merged through PR #51 |
| Additional governance issues | WFA-041 is issue #44; WFA-042 is issue #46; WFA-043 is issue #48; WFA-044 is issue #50 |
| Labels | Current label list contains only GitHub defaults; required `task`, `ws:*`, `contract-change` and `blocked` labels are absent |
| Milestones | Not verifiable through the available connector; the metadata sync PR is not merged or run |
| GitHub Environments and security settings | Could not be verified through the connected interface |
| AWS | No production deployment evidence found; account bootstrap is Phase 8, after the AWS-free Phase 7 release gate and WFA-035 policy approval |

### Governance blockers

1. All currently listed branches report `protected: false`, and no active `protect-main` ruleset is returned. Branch protection must be configured before Phase 0 can close.
2. GitHub environments, production approval rules, secret scanning and push protection remain unverified.
3. CODEOWNERS routes all paths to the project lead. Keep Code Owner review disabled while the project is single-maintainer; require ordinary independent PR review for sensitive changes.
4. Issues exist, but phase milestones and labels still need to be created and applied. PR #49's idempotent sync script is merged and CI passed; it still needs to be run against the repository to apply milestones and labels.
5. Required CI check names are `pr-title`, `verify`, `terraform` and `secrets`; each has completed successfully on recent PR runs. Confirm their exact names again when configuring the ruleset.

Collaborator permissions and workstream assignments are not delivery gates. Continue implementation in single-maintainer mode; external reviews are welcome.

PR #41 records the verified repository-side findings and the manual settings still required. The connected GitHub interface used for this audit does not expose the required repository-administration mutations.

## Pull request implementation and review history

| PR | Work item | State | Audit result |
|---|---|---|---|
| #1 | WFA-005 — data schemas and fixtures | Merged | Project-lead approval recorded after adding root-depth-zero enforcement and depth-6/depth-7 boundary tests; all four CI checks passed; merged as `b73cfb9b23d580166e86079b4040e22fd0fcbc3f` |
| #41 | WFA-001 — governance audit | Merged | Bootstrap guide separates GitHub governance from AWS account readiness, removes collaborator permissions as a delivery gate, and records the settings evidence still required; CI passed on the merged head |
| #42 | WFA-006 — API mocks | Merged | Six mocks reconcile leave/headcount arithmetic, attrition scoring/ranking, shared employee identity, 15-minute health cadence and org-tree warnings; contract regression tests passed CI |
| #43 | WFA-007 — UI direction | Merged | Direction A — Executive Signal approved by project lead; light-only palette, typography, layout, chart semantics and accessibility requirements recorded; CI passed |
| #45 | WFA-041 — contract clarifications | Merged | OpenAPI 3.1 calendar-month and exactly-one-of-each-factor constraints plus regression tests merged; ADR-0010 Accepted by project lead under single-maintainer model; synthetic-only and cost guardrails clarified |
| #47 | WFA-042 — audit and roadmap realignment | Merged | Adds 12-phase GitHub-first/AWS-second roadmap, durable phase execution ledger, repository implementation/security audit and corrected README/team brief; latest documentation edits require review before merge |
| #49 | WFA-043 — backlog metadata sync | Merged | Idempotent script and tests now discover existing issues/PRs and plan milestone/label synchronization; script still must be executed to apply metadata |
| #51 | WFA-044 — backlog phase alignment | Merged | Canonical Markdown/JSON backlog maps all 41 WFA items to Phase 0–11 milestones; WFA-003/WFA-035 moved to Phase 6, WFA-002 to Phase 8 and WFA-009 to local/moto-only Phase 2; CI passed |
| #52 | WFA-009 — deterministic seed | Merged | Local-only synthetic dataset (94 employees, 166 leave records at the default reference date, 300 recruitment events); hierarchy validation; employment-bounded leave; bounded exponential retry; deterministic checksum; CI passed |
| #53 | WFA-010 — seed validation | Closed — superseded | Stacked branch was replaced with a clean main-based PR after WFA-009 merged; all intended test changes were preserved in PR #60 |
| #60 | WFA-010 — seed integrity and moto tests | Merged | Main-based replacement PR; schema conformance, employment-date boundaries, pinned checksum, retry/backoff and moto idempotency |
| #68 | WFA-011 — headcount metrics | Merged | Month-end headcount, hires and departures by department and total; hire/termination boundary tests |
| #69 | WFA-012 — leave utilisation | Merged | Department utilisation, zero-headcount safety and prior-three-month average tests |
| #70 | WFA-013 — recruitment funnel | Merged | Cohort-based five-stage funnel, monotonicity and empty-cohort tests |
| #71 | WFA-014 — attrition risk scoring | Merged | Documented 40/35/25 scoring, tenure/band boundaries, leave window, deterministic ranking |
| #72 | WFA-015 — aggregator handler | Merged | Twelve-month orchestration, DynamoDB pagination and bounded retries, EMF, moto idempotency; CI passed |
| #73 | WFA-016 — golden regression | Merged | Canonical SHA-256 fingerprints for all 580 analytics rows and 80 risk rows; deterministic moto golden tests |
| #54 | WFA-003 — Terraform roots | Draft | Phase 6 offline dev/prod root skeleton and output contract; CI formatting/validation green; intentionally draft until Phase 6 |
| #55 | WFA-004 — OIDC deploy gate | Draft | Phase 10 fail-closed deployment configuration; CI green; live AWS/OIDC deployment deferred until Phase 8/9 prerequisites |

PR #1 is merged: root depth is 0, six manager edges pass, and seven fail; all four required checks passed. PR #42 and #43 are merged after their contract/design checks passed. PR #45 is merged after accepting ADR-0010 in single-maintainer mode; the final backlog sync used the canonical merged Phase 0–11 files from PR #51. PR #52 and PR #60 completed Phase 2. PRs #68–#73 completed Phase 3: headcount, leave utilisation, recruitment funnel, risk scoring, the idempotent aggregator and golden regression suite. The latest Phase 3 CI passed with 86 tests, Ruff, OpenAPI, secrets and Terraform checks; two non-failing jsonschema deprecation warnings remain. The aggregator's moto run verifies 579 metric rows, one seven-day success marker and 80 active-employee risk rows. No AWS credentials or resources were used.

## Backlog reconciliation — canonical 41 work items

Status definitions:
- **In review:** implementation exists on an open PR but is not merged.
- **Partial:** some scaffolding/configuration exists, but acceptance criteria are not met.
- **Not started:** required implementation files or evidence are absent from the inspected main branch.
- **Deferred:** intentionally held until the AWS phase.

| ID | Status | Evidence / gap |
|---|---|---|
| WFA-001 | Partial / blocked | PR #41 records governance gaps. Branch ruleset, environments, security settings, labels and milestones remain outstanding. Collaborator permissions and workstream claims are not required; the ruleset design keeps Code Owner review disabled while the project lead owns all paths. |
| WFA-002 | Deferred | Phase 8 AWS account bootstrap; requires Phase 7 approval and WFA-035's reviewed least-privilege role policies; no account evidence reviewed or resources created. |
| WFA-003 | In review (draft PR #54) | Phase 6 offline Terraform root skeleton and eight output placeholders exist for dev/prod; CI formatting/validation is being rerun. No AWS access or resource creation. |
| WFA-004 | In review (draft PR #55) | Deployment workflow now fails closed when the required OIDC role variable or Terraform root is missing; no AWS deployment evidence, correctly deferred until Phase 10. |
| WFA-005 | Complete | PR #1 merged with five schemas, fixtures, hierarchy depth enforcement and depth-6/depth-7 tests. |
| WFA-006 | Complete | PR #42 merged six mock JSON responses and OpenAPI contract validation tests. |
| WFA-007 | Complete | PR #43 merged three visual directions; Direction A — Executive Signal was approved by the project lead. |
| WFA-008 | Not started | DynamoDB module contains README placeholder only. |
| WFA-009 | Complete | PR #52 merged. Deterministic local-only generator; 80 active + 14 terminated employees, department distribution, hierarchy checks, 12-month recruitment seed, employment-bounded leave, batch writes and bounded retry/backoff. |
| WFA-010 | Complete | PR #60 merged. 44 tests pass; generated source records match Phase 1 schemas; pinned checksum `5c8a43ff130332e78bdd3956528b1aab169e0f84162a8cbcc9c89b324084c9b3`; employment-date edge cases and moto idempotency verified. |
| WFA-011 | Complete | PR #68 merged month-end headcount, hires and departures by department and total; boundary tests pass. |
| WFA-012 | Complete | PR #69 merged monthly leave utilisation and preceding-three-month average, including zero-denominator handling. |
| WFA-013 | Complete | PR #70 merged cohort-based received/shortlisted/interviewed/offered/joined counts and monotonicity tests. |
| WFA-014 | Complete | PR #71 merged the documented 40/35/25 risk formula, factor explanations, tenure lookup and risk bands. |
| WFA-015 | Complete | PR #72 merged the 12-month handler, paginated scans, bounded DynamoDB retries, idempotent writes, success TTL row and EMF logging. |
| WFA-016 | Complete | PR #73 merged moto-backed golden tests and fingerprints for 580 analytics rows and 80 risk rows. |
| WFA-017 | Not started | Compute Terraform module contains README placeholder only. |
| WFA-018 | Not started | Cognito Terraform module contains README placeholder only. |
| WFA-019 | Not started | Shared Lambda library implementation absent. |
| WFA-020 | Not started | api_metrics handler implementation absent. |
| WFA-021 | Not started | api_attrition handler implementation absent. |
| WFA-022 | Not started | api_org handler implementation absent. |
| WFA-023 | Not started | API Terraform module contains README placeholder only. |
| WFA-024 | Partial | PR #42 adds OpenAPI/mock and mock-arithmetic regression tests; live handler contract tests for the six endpoints are absent. |
| WFA-025 | Not started | health_snapshot handler and schedule implementation absent. |
| WFA-026 | Not started | Frontend SPA shell and PKCE login implementation absent. |
| WFA-027 | Not started | Headcount and leave chart implementation absent. |
| WFA-028 | Not started | Recruitment funnel and risk distribution chart implementation absent. |
| WFA-029 | Not started | Sortable attrition table implementation absent. |
| WFA-030 | Not started | D3 organisation chart implementation absent. |
| WFA-031 | Not started | System health widget implementation absent. |
| WFA-032 | Not started | Frontend Terraform module contains README placeholder only. |
| WFA-033 | Not started | Responsive and accessibility audit evidence absent. |
| WFA-034 | Not started | Monitoring Terraform module contains README placeholder only. |
| WFA-035 | Partial | PR #51 corrects WFA-035 to depend only on WFA-003 and WFA-041 in Phase 6; policy files and scans remain outstanding. |
| WFA-036 | Deferred | Game day requires a deployed dev environment; no report exists. |
| WFA-037 | Not started | scripts/smoke.sh absent. |
| WFA-038 | Deferred | No v1.0.0 release or production verification evidence. |
| WFA-039 | Partial | Architecture image exists and is referenced by README; final screenshots, docs/img export and verified live link are absent. |
| WFA-040 | Not started | docs/DEMO.md absent. |
| WFA-041 | Complete | PR #45 merged the accepted ADR-0010, OpenAPI 3.1 month/factor constraints, regression tests, synthetic-only v1 rule and cost guardrail clarifications. |

## Phase status

### Phase 0 — Repository audit and governance
**Partially complete.** Repository, branch, PR and workflow evidence has been recorded; the 41-item canonical backlog and Phase 0–11 mapping are merged through PR #51. The phase cannot close until branch protection, GitHub environments/security settings, labels and milestones are verified. The project proceeds in single-maintainer mode; collaborator permissions and workstream claims are not gates.


## Phase 1 — Product specification and architecture freeze
**Complete — 2026-12-05.** WFA-005 / PR #1, WFA-006 / PR #42, WFA-007 / PR #43 and WFA-041 / PR #45 are merged. The five data-table schemas and fixtures are machine-validated; hierarchy depth uses root depth 0 with depth 6 accepted and depth 7 rejected. All six API mocks validate against OpenAPI and include cross-endpoint/arithmetic regression coverage. Direction A — Executive Signal is selected and recorded, light-mode only, with palette, typography, layout, chart semantics and accessibility requirements. ADR-0010 is Accepted by the project lead as sole active maintainer; it closes the calendar-month and factor-cardinality gaps, confirms synthetic-only v1, defines the privacy/security gate for any future real HR data, and treats $0 as a cost objective rather than a guarantee. Phase 1 contracts are frozen; future contract changes require a new ADR and tests. Phase 0 governance remains independently blocked by repository administration settings.

## Phase 3 — Analytics and intelligence engine
**Complete — 2026-12-05.** WFA-011 through WFA-016 are merged in PRs #68–#73. The engine calculates month-end headcount, hires and departures for all eight departments and total; monthly leave utilisation and the preceding-three-month average; cohort recruitment funnel counts; and transparent attrition-risk scores with component points and deterministic ranking. The handler scans all source pages, runs a 12-month backfill, writes analytics and active-employee risk records with bounded throttling/unprocessed-item retries, emits CloudWatch EMF and writes a seven-day last-success marker. Moto verifies idempotency and retry behavior. The committed golden fingerprints pin all 580 analytics rows and 80 risk rows for the deterministic seed. Latest CI: **86 tests passed**. No AWS credentials, resources or deployment were used.

## Phase 4 — Backend APIs and application authorisation
**Not started.** OpenAPI and six mock responses exist, but shared runtime/auth/error handling and API Lambda handlers are not implemented on main. Next: WFA-019–WFA-022 and WFA-024.

## Phase 5 — Frontend and dashboard
**Not started.** Approved Executive Signal design direction and six mock payloads exist, but there is no SPA entrypoint, PKCE login, dashboard view implementation or frontend styling on main. Next: WFA-026–WFA-031.
## Next required actions

1. Complete the remaining WFA-001 repository-administration settings and attach evidence: protect-main ruleset, required checks/reviews, dev/prod environments, production reviewer/tag restrictions, secret scanning and push protection.
2. Run the merged WFA-043 backlog sync script in dry-run mode, inspect the plan, then apply it to create/apply the Phase 0–11 milestones and required labels to existing issues and PRs.
3. Keep the repository in single-maintainer mode; collaborator permissions and workstream claims are not delivery gates. Keep CODEOWNERS accurate and Code Owner review disabled while the project lead owns all paths.
4. Use the phase execution ledger in docs/06-sdlc-roadmap.md as the current status source of truth; the audit is a supporting evidence record.
5. Begin Phase 4 WFA-019–WFA-022 and WFA-024 (backend APIs and application authorisation). Phase 3 is complete; Phases 4–5 remain unimplemented on main. Do not start AWS provisioning until the Phase 7 release-readiness gate is approved.
