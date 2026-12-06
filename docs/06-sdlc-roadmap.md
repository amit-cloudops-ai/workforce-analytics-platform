# 06. SDLC roadmap — GitHub first, AWS second

**Non-negotiable sequencing rule:** Complete Phases 0–7 in GitHub before creating AWS infrastructure. Phase 7 is the formal release-readiness gate. AWS account bootstrap and resource provisioning begin only after that gate passes.

The original backlog IDs remain the execution source of truth. This roadmap changes the order in which AWS-specific work is allowed to begin; it does not waive any acceptance criteria.

Supporting governance PRs #47 (audit), #49 (metadata sync) and #51 (phase/backlog alignment) are planning and repository-maintenance artefacts, not additional product work items in the canonical 41-item backlog.

## Phase execution ledger — 2026-12-06

This ledger is the durable cross-chat status record. Update it whenever a phase gate changes. A phase is **Complete** only when its exit criteria are evidenced on the merged `main` branch; an open PR is **In review**, not complete.

| Phase | Status | Implemented / evidence | Remaining to close |
|---|---|---|---|
| **0. Repository audit and governance** | **Blocked — administrative controls** | Governance guide and evidence audit merged (#41); canonical 41-item backlog and Phase 0–11 mapping merged (#51); backlog sync script merged (#49); single-maintainer model documented | Apply and verify branch ruleset/protection, required checks/review policy, dev/prod environments and production approval/tag rules, secret scanning and push protection; apply labels/milestones using the merged sync script; attach settings evidence |
| **1. Product specification and architecture freeze** | **Complete — 2026-12-05** | WFA-005 schemas/fixtures (#1), WFA-006 six API mocks (#42), WFA-007 approved Executive Signal design (#43), WFA-041 contract clarifications and accepted ADR-0010 (#45) merged; API contract tests green | No Phase 1 work remaining; future contract changes require a new ADR, producer/consumer updates and tests |
| **2. Data layer and data quality** | **Complete — 2026-12-05** | WFA-009 seed generator merged (#52); WFA-010 validation/moto tests merged (#60). Employment-bounded leave generation, Phase 1 JSON Schema validation, pinned SHA-256 checksum, bounded retry/backoff and repeat-write idempotency verified; latest CI passed (44 tests). | No Phase 2 work remains. Future source-contract changes require a new contract-change issue, schema/test updates and review. |
| **3. Analytics and intelligence engine** | **Complete — 2026-12-05** | WFA-011–WFA-016 merged in PRs #68–#73. Main now has headcount, leave utilisation/3-month average, recruitment funnel, documented attrition scoring, paginated/retrying DynamoDB aggregation handler, 12-month backfill and golden regression tests. CI passed with 86 tests; moto verifies 579 analytics metrics + success marker and 80 risk rows. | No Phase 3 work remains. Any formula/data-contract change requires an ADR, implementation review and intentional golden-baseline update. |
| **4. Backend APIs and application authorisation** | **Complete — merged to main** | WFA-019, WFA-020, WFA-021, WFA-022 and WFA-024 are implemented and merged by PR #77 (merge commit `600e4a4`). Six read-only GET routes are protected by Cognito group authorization; shared response/CORS handling, metrics/health, attrition ranking/distribution and org-tree hierarchy behavior are covered by Moto/OpenAPI contract and unit tests. The org tree enforces the canonical root-depth 0 / maximum depth 6 data-model contract. | No Phase 4 work remains. CI run #47610289607 passed on pre-merge head `a1af3cc`; post-merge main CI is being checked. WFA-023 (API Gateway Terraform) remains Phase 9 and is intentionally deferred. |
| **5. Frontend and dashboard** | **Complete — WFA-026–WFA-031 merged to main** | PRs #78–#83 deliver the Executive Signal SPA shell, Cognito PKCE client path, six read-only API routes, with visualisations for headcount, leave, recruitment funnel and attrition risk, sortable attrition review with factor details, interactive D3 organisation chart and 60-second system-health widget. Mock mode uses the six existing fixtures. | Phase 5 implementation is complete. Live Cognito/hosted-site smoke tests await WFA-018 and WFA-032 infrastructure. Next: close the Phase 6 WFA-033/WFA-003/WFA-035 PR stack after review, with WFA-001 governance as a dependency. No AWS resources have been provisioned. |
| **6. Full testing, security and reliability** | **In review — WFA-033/WFA-003/WFA-035 PR stack open** | PR #86 (accessibility), #92 (offline Terraform environment/module interface contracts), #93 (least-privilege IAM policy definitions and security CI) have successful current-head check-runs. PR #86 records Lighthouse Accessibility 100/100 at 360×800 and Playwright keyboard/focus checks. PR #93 records 14 IAM policy tests, Gitleaks and Checkov results. | PRs must be formally reviewed and merged bottom-up; WFA-001 remains a dependency for WFA-003. Plan workflow fork boundary remains to be addressed under its own allowed-path issue before plan OIDC is enabled. Checkov covers the interface-only Terraform skeleton, not concrete AWS resources. Resolve the Phase 6 checklist/backlog phase-boundary conflict; do not pull Phase 9 resources forward. No AWS activity. |
| **7. GitHub release-readiness review** | **Blocked — not approved** | WFA-046 / issue #94 prepares this evidence pack from live repository facts. | Complete Phase 0/WFA-001 settings and evidence; review/merge all Phase 6 PRs; reconcile Phase 6/Phase 9 criteria and documentation; approve the release-readiness report. No AWS infrastructure or AWS role variables. |
| **8. AWS account and cost readiness** | **Blocked by Phase 7** | Scope and safety constraints documented only | After Phase 7 approval, verify account eligibility, pricing, budget alerts, MFA, state bucket and custom least-privilege OIDC roles |
| **9. AWS infrastructure as code** | **Blocked by Phases 7–8** | Target architecture and Terraform output contract documented | Implement and review all Terraform modules; no resources before Phase 8 evidence |
| **10. CI/CD and controlled deployment** | **Blocked by Phases 7–9** | Draft fail-closed deploy workflow exists in PR #55 | Complete OIDC bootstrap and infra; prove dev deployment, protected/tagged prod deployment and rollback |
| **11. Production verification and release** | **Blocked by Phase 10** | Definition of Done and target runbook requirements documented | Smoke tests, game day, auth/API/pipeline/monitoring verification, recovery evidence, cost review and v1.0.0 release |

## Part A — GitHub-first product delivery

| Phase | Goal | Primary work items | Exit criteria |
|---|---|---|---|
| **0. Repository audit and governance** | Establish a controlled, auditable repository and team workflow | WFA-001 | Main-branch protection, required reviews/checks, GitHub environments/security settings and repository metadata verified; all 41 canonical backlog items tracked; single-maintainer ownership and README status accurate. External collaborator permissions and workstream assignments are optional, not delivery gates. |
| **1. Product specification and architecture freeze** | Agree one product, data model, API contract and visual direction | WFA-005, WFA-006, WFA-007, WFA-041 | Data schemas/fixtures reviewed; six API mocks validate against OpenAPI; one UI direction approved; requirements, scoring, data model, API and ADRs approved and frozen |
| **2. Data layer and data quality** | Build a reproducible, locally testable workforce dataset | WFA-009, WFA-010 | Deterministic seed generator; synthetic data only; hierarchy and referential integrity tests; moto coverage; reproducible checksum; no AWS required |
| **3. Analytics and intelligence engine** | Implement all workforce calculations | WFA-011 through WFA-016 | Headcount, hires, departures, leave, funnel and attrition calculations implemented; idempotent 12-month aggregation; golden tests pass |
| **4. Backend APIs and application authorisation** | Implement the six API endpoints and shared security logic | WFA-019 through WFA-022, WFA-024 | Shared auth/error/response library; API handlers; contract tests; unauthenticated and wrong-group cases proven locally; no AWS deployment |
| **5. Frontend and dashboard** | Build the complete user-facing product | WFA-026 through WFA-031 | All seven dashboard areas implemented against mocks and API contracts; responsive layouts; loading, empty and error states; approved visual direction followed |
| **6. Full testing, security and reliability** | Prove application quality and prepare the security baseline before AWS | WFA-003, WFA-033, WFA-035 | Unit, integration, contract, frontend, regression and resilience tests for the GitHub-only application pass; accessibility pass; dev/prod Terraform interface skeleton validates offline with `terraform init -backend=false`; packaging checks cover currently implemented functions; the PR-plan OIDC job excludes fork PRs before a plan role can be enabled; third-party Actions in security CI are pinned to reviewed commit SHAs; custom least-privilege OIDC and Lambda policy documents are defined and statically validated; Gitleaks and Checkov scans run; no unresolved critical/high findings without approved exception; cost/recovery language agrees with the free-tier guardrails; no AWS resources created. Resource-backed Lambda provisioning, concrete resource modules, and live smoke/game-day artefacts remain assigned to Phases 9–11 in the canonical backlog. |
| **7. GitHub release-readiness review** | Freeze and approve the release candidate before AWS | All preceding work, including WFA-003 and WFA-035 | Protected main; required checks green; all code reviewed and merged; security policies and Terraform skeleton validated offline; docs and runbooks complete; release-readiness report approved; no AWS infrastructure created |

### Phase 0 and Phase 1 rules

- One backlog item = one branch = one PR.
- Do not merge teammate work without reviewing its code, tests, CI evidence and allowed-path scope.
- Do not mark work complete from a README statement alone.
- Contract changes require an ADR, producer/consumer review, tests and project-lead approval.
- WFA-026 frontend implementation must follow the approved WFA-007 Direction A specification; it may start after the design PR is reviewed and merged.
- V1 is light-mode only; no green branding or dark-theme implementation is permitted.
- WFA-005 is complete and merged with depth-6/depth-7 boundary tests. WFA-041 / ADR-0010 is accepted and merged; the Phase 1 specification freeze is complete.
- Workstream assignments are optional for this single-maintainer delivery plan; keep CODEOWNERS accurate and do not require Code Owner approval while all paths are owned by the project lead. External reviews are welcome but do not block implementation progress.

## Part B — AWS account and production delivery

| Phase | Goal | Primary work items | Exit criteria |
|---|---|---|---|
| **8. AWS account and cost-readiness** | Prove the account can host the intended design within the approved budget | WFA-002 | Account plan, credits and expiry recorded; service eligibility and regional pricing verified; MFA, budgets and billing alerts configured; OIDC roles use the reviewed custom least-privilege policies from WFA-035; role variables are set only after roles exist; no application stack deployed yet |
| **9. Infrastructure as Code** | Build the serverless infrastructure from reviewed Terraform | WFA-008, WFA-017, WFA-018, WFA-023, WFA-025, WFA-032, WFA-034 | Dev/prod Terraform modules validate; provisioned DynamoDB capacity stays within the approved design ceiling; Cognito, Lambda, API, S3/CloudFront, schedules and monitoring have least-privilege policies; plans reviewed before apply |
| **10. CI/CD and controlled deployment** | Prove repeatable deployment using GitHub OIDC | WFA-004 | CI plan is reviewable; dev deploys through OIDC; no static AWS keys; production deploy restricted to version tags and protected approval; rollback path tested |
| **11. Production verification and release** | Prove the live system and publish v1.0.0 | WFA-036, WFA-037, WFA-038, WFA-039, WFA-040 | Game day and smoke tests pass; HTTPS, auth, role restrictions, APIs, aggregation, monitoring, reseed/redeploy recovery and Terraform-state recovery are verified; prohibited DynamoDB backups/PITR remain disabled; cost alerts and actual spend are reviewed without treating $0 as a guarantee; DoD evidence complete; release tag and demo documentation published |

## Workstream parallelism

- Platform, data and API/frontend are logical work areas, not staffing dependencies. One maintainer can deliver them sequentially or in parallel without waiting for external workstream claims.
- All application work remains GitHub/local-only through Phase 7. AWS credentials, remote state access and resource provisioning are prohibited until the Phase 7 gate passes.
- The project lead owns integration and contract decisions. External contributors and reviews may accelerate delivery but are optional; CODEOWNERS must never imply unconfirmed ownership.

## Release and rollback

1. Complete all Phase 0–7 exit criteria and approve the release-readiness report.
2. Complete account and cost-readiness before creating application resources.
3. Deploy dev through OIDC, validate, then deploy production from an approved version tag.
4. Verify the production Definition of Done with evidence.
5. Roll back application releases using the previous approved tag. Do not destroy stateful resources as a routine rollback.

**AWS gate:** No AWS infrastructure deployment before Phase 7 is formally approved.
