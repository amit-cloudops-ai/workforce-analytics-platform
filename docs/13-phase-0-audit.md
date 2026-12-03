# Phase 0 repository audit — 2026-12-03

## Executive result

**Repository status: pre-production.** The repository contains a substantial product specification, architecture documentation, CI workflows and backlog, but the application services, frontend and Terraform modules are still largely placeholders. No verifiable production deployment or completed AWS application stack was found in the repository evidence reviewed.

The audit is a point-in-time snapshot. Open PRs are not merged implementation, PR descriptions are not independent test evidence, and a workflow configured to skip when AWS settings are absent is not proof of deployment.

## Repository and governance evidence

| Area | Verified state |
|---|---|
| Repository | Public; default branch main |
| Main branch | GitHub reports main as unprotected |
| Original branches at audit start | main and wfa-005-data-model; both reported protected=false |
| Rulesets | Repository rulesets endpoint returned an empty list |
| Collaborator sush-kush | Write permission |
| Collaborator dggk78 | Read permission; WFA-001 requires Write |
| CODEOWNERS | All paths currently assigned to amit-cloudops-ai |
| Workstream ownership | A, B and C owner cells remain unclaimed in docs/07 |
| GitHub Issues | WFA-001 through WFA-040 are represented by issue tracking entries; WFA-005 is represented by PR #1 |
| Additional governance issues | WFA-041 is issue #44; WFA-042 is issue #46; WFA-043 is issue #48 |
| Milestones and labels | Not configured/verified by the connected GitHub interface; issue entries were created without milestone or label assignment |
| GitHub Environments and security settings | Could not be verified through the connected interface |
| AWS | No production deployment evidence found; AWS work remains deferred until Phase 7 passes |

### Governance blockers

1. Gopi's repository permission is Read, not Write.
2. No active protect-main ruleset was returned; main is reported unprotected.
3. GitHub environments, production approval rules, secret scanning and push protection remain unverified.
4. The workstream ownership table is blank, and CODEOWNERS still routes every path to the project lead.
5. Issues exist, but milestones and labels still need to be created and applied. PR #49 adds an idempotent sync script; its four CI checks now pass, but it has not yet been merged or run against the repository.
6. Required CI check names must be confirmed from successful workflow runs before they are added to branch rules.

PR #41 records the verified repository-side findings and the manual settings still required. The connected GitHub interface used for this audit does not expose the required repository-administration mutations.

## Open pull requests and review state

| PR | Work item | State | Audit result |
|---|---|---|---|
| #1 | WFA-005 — data schemas and fixtures | Open | Review submitted with changes requested: enforce the documented maximum hierarchy depth and test the depth-6/depth-7 boundary |
| #41 | WFA-001 — governance audit | Open | Records current settings and blockers; does not claim settings are complete |
| #42 | WFA-006 — API mocks | Open | Six endpoint mocks and OpenAPI response contract test added; CI evidence still required |
| #43 | WFA-007 — UI direction | Open | Three visual directions proposed; project-lead selection pending |
| #45 | WFA-041 — contract clarifications | Open | Proposed API/data/cost contract corrections; latest CI run passed; explicit lead approval required |
| #47 | WFA-042 — audit and roadmap realignment | Open | Audit/roadmap PR; all four required CI checks pass on the latest head |
| #49 | WFA-043 — backlog metadata sync | Open | Syncs labels/milestones to existing issues and PRs; all four required CI checks pass on the latest head |

The initial audit found no reviews on PR #1. A formal REQUEST_CHANGES review has since been submitted. GitHub Actions check runs show all four required checks (pr-title, verify, terraform and secrets) completed successfully on PRs #41, #42, #43, #45, #47 and #49. An earlier commit on PR #45 failed verify before the OpenAPI file was repaired; the latest head passed. PR #49 needed two lint/import corrections; its latest head now passes all four checks. The WFA-005 review state remains REQUEST_CHANGES. PR #1's existing CI run passed, but its review remains REQUEST_CHANGES.

## Backlog reconciliation — original 40 work items

Status definitions:
- **In review:** implementation exists on an open PR but is not merged.
- **Partial:** some scaffolding/configuration exists, but acceptance criteria are not met.
- **Not started:** required implementation files or evidence are absent from the inspected main branch.
- **Deferred:** intentionally held until the AWS phase.

| ID | Status | Evidence / gap |
|---|---|---|
| WFA-001 | Partial / blocked | PR #41 records governance gaps. Gopi Write permission, ruleset, environments and security settings remain outstanding. |
| WFA-002 | Deferred | AWS account bootstrap; no account evidence reviewed or resources created. |
| WFA-003 | Partial | dev/prod provider and version files exist; no complete root Terraform configuration/backend/module calls. |
| WFA-004 | Deferred | Deploy workflow exists but explicitly skips when role variables or Terraform root files are missing; no successful deployment evidence. |
| WFA-005 | In review | PR #1 adds five schemas, fixtures and tests; requested changes for depth-6/depth-7 enforcement. |
| WFA-006 | In review | PR #42 adds six mock JSON responses and OpenAPI contract validation test. |
| WFA-007 | In review | PR #43 adds three visual directions; lead approval pending. |
| WFA-008 | Not started | DynamoDB module contains README placeholder only. |
| WFA-009 | Not started | data/seed.py absent. |
| WFA-010 | Not started | tests/unit/test_seed.py absent. |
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
| WFA-024 | Partial | WFA-006 mock contract test is proposed in PR #42; handler contract tests for the six endpoints are absent. |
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
| WFA-035 | Partial | Gitleaks workflow is present; Checkov/tfsec and least-privilege AWS role implementation/review remain outstanding. |
| WFA-036 | Deferred | Game day requires a deployed dev environment; no report exists. |
| WFA-037 | Not started | scripts/smoke.sh absent. |
| WFA-038 | Deferred | No v1.0.0 release or production verification evidence. |
| WFA-039 | Partial | Architecture image exists and is referenced by README; final screenshots, docs/img export and verified live link are absent. |
| WFA-040 | Not started | docs/DEMO.md absent. |

## Phase status

### Phase 0 — Repository audit and governance
**Partially complete.** Repository, branch, PR, collaborator and workstream evidence has been recorded; the original 40 work items are tracked. The phase cannot close until the GitHub settings blockers, workstream claims, labels and milestones are resolved with evidence.

### Phase 1 — Product specification and architecture freeze
**In progress.** Core requirements, architecture, data model, scoring and OpenAPI contracts already exist. WFA-005, WFA-006, WFA-007 and WFA-041 are in review. Phase 1 cannot close until the PRs are reviewed/merged, CI passes, the visual direction is selected and contract decisions are approved.

## Next required actions

1. Complete WFA-001 GitHub administration settings and attach evidence.
2. Review and resolve WFA-005 depth validation findings with the data workstream owner.
3. Obtain project-lead selection for Direction A, B or C in WFA-007.
4. Review and approve or reject ADR-0010 in WFA-041.
5. Verify CI on PRs #1, #41, #42, #43 and #45; merge only after required reviews and checks.
6. Confirm Sushmitha and Gopi workstream claims; update CODEOWNERS only after ownership is explicit.
7. After PR #49 merges (and PR #45 if WFA-041 is to be included), run the backlog sync script in dry-run mode, review the plan, then run --apply to create/apply the four GitHub milestones and backlog labels to existing issues and PRs.
8. Do not begin AWS provisioning until the Phase 7 release-readiness gate is approved.
