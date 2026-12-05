# Phase 0 and Phase 1 repository audit — 2026-12-05

## Executive result

**Repository status: pre-production.** The repository contains a substantial product specification, architecture documentation, CI workflows and backlog, but the application services, frontend and Terraform modules are still largely placeholders. No verifiable production deployment or completed AWS application stack was found in the repository evidence reviewed.

The audit is a point-in-time snapshot. Open PRs are not merged implementation, PR descriptions are not independent test evidence, and a workflow configured to skip when AWS settings are absent is not proof of deployment.

## Full repository implementation audit

### Current main-branch inventory

The main branch is still a specification and scaffold, not a functioning application:

- `services/`: README placeholders exist, but the five Lambda entrypoints and shared runtime library are absent.
- `frontend/`: README placeholders exist, but there is no SPA entrypoint, JavaScript, CSS, login flow or dashboard implementation. The six mock payloads and their contract test are still in PR #42.
- `infra/modules/`: module READMEs exist, but the data, compute, auth, API, frontend and monitoring Terraform resources are not implemented.
- `infra/envs/`: provider/version configuration exists. PR #54 adds only dev/prod root locals and output placeholders; it is deliberately draft and creates no resources.
- `data/`: schemas and fixtures are merged. The deterministic seed generator and moto tests are in open PRs #52/#53, not main.
- `tests/`: the merged test suite primarily validates schemas and cross-record fixtures. Aggregator, scoring, golden-output, Lambda API, frontend, integration and end-to-end test coverage is not yet implemented.
- `scripts/`: verify and packaging scripts exist; the production smoke test `scripts/smoke.sh` does not.
- No AWS application stack or production deployment evidence was found.

### Cross-cutting engineering findings

1. **A green CI run currently proves scaffold quality, not product completeness.** `scripts/verify.sh` intentionally skips missing code/tests and `scripts/package.sh` exits successfully when it packages zero Lambda functions. Phase 6 must add explicit completeness assertions for all five handlers, required frontend assets, Terraform modules, golden tests and smoke-test artefacts before the Phase 7 release gate.
2. **The PR plan workflow needs a fork boundary before AWS access.** `.github/workflows/plan.yml` requests `id-token: write` for `pull_request` jobs and has no explicit same-repository-head guard. Before a plan role is configured, restrict the job to `github.event.pull_request.head.repo.full_name == github.repository` and verify the role trust policy cannot be assumed by fork PRs.
3. **Action references are not immutable.** CI/deploy/plan workflows currently use major-version tags such as `actions/checkout@v4`, while `AGENTS.md` requires exact pinning. Phase 6 must pin third-party actions to reviewed commit SHAs and add automated dependency/security scanning.
4. **The deploy workflow must not report a successful release without the product.** Main currently skips when the role/root is absent; PR #55 changes missing OIDC/Terraform prerequisites to hard failures. The frontend publish step still treats a missing `frontend/index.html` as success; make that a hard failure once Phase 10 is enabled.
5. **Cost and recovery language needs one consistent contract.** `docs/08-free-tier-guardrails.md` correctly says $0 is a target, not a guarantee, but the charter/Definition of Done still phrase $0 as a hard finish condition. The runbook says DynamoDB backups are intentionally absent, while the roadmap mentions backup/recovery. Reconcile these before Phase 7: verify budgets/actual spend and document reseed/redeploy plus versioned Terraform-state recovery; do not promise a $0 bill or introduce prohibited backups/PITR.
6. **The seed command integration was inconsistent.** The old Makefile passed unsupported `--env` to a local-only CLI. PR #52 now changes `make seed` to run `--dry-run`; the README command is aligned in this audit branch. Latest PR #52 CI passes on the corrected head.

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
| GitHub Issues | WFA-001 through WFA-040 are in the current canonical backlog; WFA-041 is issue #44 / PR #45 and its backlog entry is proposed in WFA-044 PR #51, pending merge |
| Additional governance issues | WFA-041 is issue #44; WFA-042 is issue #46; WFA-043 is issue #48; WFA-044 is issue #50 |
| Labels | Current label list contains only GitHub defaults; required `task`, `ws:*`, `contract-change` and `blocked` labels are absent |
| Milestones | Not verifiable through the available connector; the metadata sync PR is not merged or run |
| GitHub Environments and security settings | Could not be verified through the connected interface |
| AWS | No production deployment evidence found; account bootstrap is Phase 8, after the AWS-free Phase 7 release gate and WFA-035 policy approval |

### Governance blockers

1. All currently listed branches report `protected: false`, and no active `protect-main` ruleset is returned. Branch protection must be configured before Phase 0 can close.
2. GitHub environments, production approval rules, secret scanning and push protection remain unverified.
3. CODEOWNERS routes all paths to the project lead. Keep Code Owner review disabled while the project is single-maintainer; require ordinary independent PR review for sensitive changes.
4. Issues exist, but phase milestones and labels still need to be created and applied. PR #49 adds an idempotent sync script; its CI passed, but it has not yet been merged or run against the repository.
5. Required CI check names are `pr-title`, `verify`, `terraform` and `secrets`; each has completed successfully on recent PR runs. Confirm their exact names again when configuring the ruleset.

Collaborator permissions and workstream assignments are not delivery gates. Continue implementation in single-maintainer mode; external reviews are welcome.

PR #41 records the verified repository-side findings and the manual settings still required. The connected GitHub interface used for this audit does not expose the required repository-administration mutations.

## Open pull requests and review state

| PR | Work item | State | Audit result |
|---|---|---|---|
| #1 | WFA-005 — data schemas and fixtures | Merged | Project-lead approval recorded after adding root-depth-zero enforcement and depth-6/depth-7 boundary tests; all four CI checks passed; merged as `b73cfb9b23d580166e86079b4040e22fd0fcbc3f` |
| #41 | WFA-001 — governance audit | Open | Guide keeps Phase 0 GitHub-only, defers AWS role ARNs to Phase 8, requires WFA-035 policies and an independent prod approver; collaborator permissions are not a delivery gate; previous head CI passed, latest guide-only update has no run yet |
| #42 | WFA-006 — API mocks | Open | Six mocks now reconcile whole-day leave with each prior month's headcount, attrition scoring/ranking, shared employee identity, 15-minute health cadence, orphan handling and 14 seeded departures; latest CI green, Codex review completed with no findings |
| #43 | WFA-007 — UI direction | Open | Direction A — Executive Signal selected; control boundary measures 3.11:1 on Subtle surface; rejected B/C comparisons and color-vision-safe chart tokens are documented; latest CI green and Codex re-review found no major issues; Sushmita review pending |
| #45 | WFA-041 — contract clarifications | Open | OpenAPI 3.1 and regression tests cover month/factor constraints; hard-banned services are unconditional; CI and latest code review green; project-lead approval recorded in ADR-0010; data/API owner approvals remain pending |
| #47 | WFA-042 — audit and roadmap realignment | Open | Roadmap places offline Terraform and least-privilege policy design in Phase 6, keeps Phase 7 AWS-free, defers account bootstrap to Phase 8, and records the full implementation/security audit; latest CI run is queued; cross-PR backlog corrections are in PR #51 |
| #49 | WFA-043 — backlog metadata sync | Open | Syncs labels/milestones to existing issues and PRs; all four required CI checks pass on the latest head |
| #51 | WFA-044 — backlog phase alignment | Open | Adds WFA-041 and maps all 41 work items to explicit Phase 0–11 milestones; moves WFA-003/WFA-035 to Phase 6 and WFA-002 to Phase 8; makes WFA-009 local/moto-only in Phase 2; CI green; coordinated with #41/#47 |
| #52 | WFA-009 — deterministic seed | Open | Local-only synthetic dataset (94 employees, 172 leave records, 300 recruitment events); root-first hierarchy; bounded exponential retry for unprocessed batches; custom reference-date validation; latest CI green; independent review and Codex re-review pending |
| #53 | WFA-010 — seed validation | Open | Moto-backed tests cover counts, distribution, hierarchy, month-contained leave, pinned checksum, idempotency, retry exhaustion and non-default reference dates; latest CI green; independent review pending |
| #54 | WFA-003 — Terraform roots | Draft | Phase 6 offline dev/prod root skeleton and output contract; CI formatting/validation green; intentionally draft until Phase 6 |
| #55 | WFA-004 — OIDC deploy gate | Draft | Phase 10 fail-closed deployment configuration; CI green; live AWS/OIDC deployment deferred until Phase 8/9 prerequisites |

PR #1 is merged: root depth is 0, six manager edges pass, and seven fail; all four required checks passed. PR #42 has green CI and a clean Codex review; Sushmita's independent review is pending. PR #43 has green CI after fixing control-boundary contrast, preserving full B/C comparisons and specifying color-vision-safe series tokens; Codex re-review found no major issues and Sushmita's independent review is pending. PR #45 has green CI and no major code-review findings; ADR-0010 records the project-lead approval, but data/API owner approvals remain pending. PR #47's roadmap phase dependencies are coordinated with the corrected canonical backlog in PR #51. PR #52 and #53 contain the local deterministic seed generator and moto-backed validation tests; both latest CI runs pass after fixing the CEO-root cycle, bounded UnprocessedItems backoff, non-default reference-date validation and retry tests. Independent review remains pending.

## Backlog reconciliation — original 40 work items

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
| WFA-006 | In review | PR #42 adds six mock JSON responses and OpenAPI contract validation test. |
| WFA-007 | In review | PR #43 adds three visual directions; lead approval pending. |
| WFA-008 | Not started | DynamoDB module contains README placeholder only. |
| WFA-009 | In review | PR #52 adds deterministic local/moto seed generation, validation and idempotent batch writes; latest CI passed. |
| WFA-010 | In review | PR #53 adds count, distribution, hierarchy, leave, checksum and moto idempotency tests; latest CI passed. |
| WFA-011 | Not started | Headcount aggregation implementation absent. |
| WFA-012 | Not started | Leave utilisation implementation absent. |
| WFA-013 | Not started | Recruitment funnel implementation absent. |
| WFA-014 | Not started | Attrition scoring module absent. |
| WFA-015 | Not started | Aggregator handler and I/O implementation absent. |
| WFA-016 | Not started | Golden expected-output files and test absent. |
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

## Phase status

### Phase 0 — Repository audit and governance
**Partially complete.** Repository, branch, PR and workflow evidence has been recorded; the 41-item canonical backlog and Phase 0–11 mapping are proposed in PR #51. The phase cannot close until branch protection, GitHub environments/security settings, labels and milestones are verified. The project proceeds in single-maintainer mode; collaborator permissions and workstream claims are not gates.

### Phase 1 — Product specification and architecture freeze
**In progress.** WFA-005 is complete and merged with schemas, fixtures and root-depth-zero enforcement (depth 6 passes; depth 7 fails). WFA-006's six mocks reconcile to the OpenAPI contract and pass CI; independent review is pending. WFA-007 Direction A — Executive Signal is selected; the latest proposal corrects non-text contrast on the Subtle surface and documents all three evaluated directions; independent review is pending. WFA-041 / ADR-0010 has OpenAPI 3.1 factor-cardinality constraints plus regression tests for calendar months and factor uniqueness; it records synthetic-only v1 and a privacy/security gate before real HR data. The project-lead approval is recorded, but data-workstream and API-workstream approvals remain pending, so ADR-0010 remains Proposed and is not adopted. Phase 1 cannot close until PR #42, #43 and #45 are independently reviewed and merged, ADR-0010 owner approvals are recorded, and the Phase 0 governance gate is complete. PR #51 aligns the canonical backlog to explicit Phase 0–11 milestones and corrects WFA-003, WFA-009 and WFA-035 dependencies; merge it with PR #47 before relying on the revised gates.

## Next required actions

1. Complete WFA-001 GitHub administration settings and attach evidence; WFA-001 no longer depends on AWS role variables.
2. Continue in single-maintainer mode. Collaborator permissions and workstream claims are not required; keep CODEOWNERS consistent with the project lead's ownership.
4. Obtain Sushmitha's review on PR #43, then merge after required review and checks.
5. Obtain explicit project-lead, data-workstream and API-workstream approval or rejection of ADR-0010 in WFA-041; confirm WFA-035 policy ownership and review.
6. Obtain the remaining data-workstream and API-workstream approvals for ADR-0010; do not merge or adopt it until both are recorded.
7. Review and merge PRs #41, #42, #43, #45, #47, #49 and #51 only after their individual acceptance criteria, required reviews and CI checks pass.
8. After PR #49 and PR #51 merge, run the backlog sync script in dry-run mode, inspect the plan, then run --apply to create/apply the milestones and labels to existing issues and PRs.
9. Do not begin AWS provisioning until the Phase 7 release-readiness gate is approved.
