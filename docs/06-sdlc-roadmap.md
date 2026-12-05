# 06. SDLC roadmap — GitHub first, AWS second

**Non-negotiable sequencing rule:** Complete Phases 0–7 in GitHub before creating AWS infrastructure. Phase 7 is the formal release-readiness gate. AWS account bootstrap and resource provisioning begin only after that gate passes.

The original backlog IDs remain the execution source of truth. This roadmap changes the order in which AWS-specific work is allowed to begin; it does not waive any acceptance criteria.

Supporting governance PRs #47 (audit), #49 (metadata sync) and #51 (phase/backlog alignment) are planning and repository-maintenance artefacts, not additional product work items in the canonical 41-item backlog.

## Part A — GitHub-first product delivery

| Phase | Goal | Primary work items | Exit criteria |
|---|---|---|---|
| **0. Repository audit and governance** | Establish a controlled, auditable repository and team workflow | WFA-001 | Main-branch protection, required reviews/checks, GitHub environments/security settings and repository metadata verified; all 41 canonical backlog items tracked; single-maintainer ownership and README status accurate. External collaborator permissions and workstream assignments are optional, not delivery gates. |
| **1. Product specification and architecture freeze** | Agree one product, data model, API contract and visual direction | WFA-005, WFA-006, WFA-007, WFA-041 | Data schemas/fixtures reviewed; six API mocks validate against OpenAPI; one UI direction approved; requirements, scoring, data model, API and ADRs approved and frozen |
| **2. Data layer and data quality** | Build a reproducible, locally testable workforce dataset | WFA-009, WFA-010 | Deterministic seed generator; synthetic data only; hierarchy and referential integrity tests; moto coverage; reproducible checksum; no AWS required |
| **3. Analytics and intelligence engine** | Implement all workforce calculations | WFA-011 through WFA-016 | Headcount, hires, departures, leave, funnel and attrition calculations implemented; idempotent 12-month aggregation; golden tests pass |
| **4. Backend APIs and application authorisation** | Implement the six API endpoints and shared security logic | WFA-019 through WFA-022, WFA-024 | Shared auth/error/response library; API handlers; contract tests; unauthenticated and wrong-group cases proven locally; no AWS deployment |
| **5. Frontend and dashboard** | Build the complete user-facing product | WFA-026 through WFA-031 | All seven dashboard areas implemented against mocks and API contracts; responsive layouts; loading, empty and error states; approved visual direction followed |
| **6. Full testing, security and reliability** | Prove application quality and prepare the security baseline before AWS | WFA-003, WFA-033, WFA-035 | Unit, integration, contract, frontend, regression and resilience tests pass; all five Lambda handlers, frontend assets, Terraform modules, golden tests and smoke-test artefacts are present; packaging/completeness checks fail on missing components; Terraform skeleton validates offline with `terraform init -backend=false`; the PR-plan OIDC job excludes fork PRs; third-party Actions are pinned to reviewed commit SHAs; custom least-privilege OIDC and Lambda policies are defined/reviewed; secret/dependency/SAST/IaC scans reviewed; accessibility pass; cost and recovery statements agree with the free-tier guardrails; no unresolved critical/high findings without approved exception; no AWS resources created |
| **7. GitHub release-readiness review** | Freeze and approve the release candidate before AWS | All preceding work, including WFA-003 and WFA-035 | Protected main; required checks green; all code reviewed and merged; security policies and Terraform skeleton validated offline; docs and runbooks complete; release-readiness report approved; no AWS infrastructure created |

### Phase 0 and Phase 1 rules

- One backlog item = one branch = one PR.
- Do not merge teammate work without reviewing its code, tests, CI evidence and allowed-path scope.
- Do not mark work complete from a README statement alone.
- Contract changes require an ADR, producer/consumer review, tests and project-lead approval.
- WFA-026 frontend implementation must follow the approved WFA-007 Direction A specification; it may start after the design PR is reviewed and merged.
- V1 is light-mode only; no green branding or dark-theme implementation is permitted.
- WFA-005 is complete and merged with depth-6/depth-7 boundary tests; ADR-0010 contract clarifications are tracked separately in WFA-041 and remain pending owner approval.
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
