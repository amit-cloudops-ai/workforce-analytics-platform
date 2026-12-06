# Phase 7 — GitHub release-readiness report

**Report date:** 2026-12-06  
**Repository:** [amit-cloudops-ai/workforce-analytics-platform](https://github.com/amit-cloudops-ai/workforce-analytics-platform)  
**Audited main commit:** `221e05654c84c7d3053effd5c50ea5aae5e2cb0c`  
**Decision:** **NOT APPROVED — BLOCKED**  
**AWS activity:** None. No AWS credentials, account calls, plan/apply, resource creation, deployment or frontend publication were performed for this report.

## 1. Executive decision

The repository has made substantial GitHub-first progress: Phases 1–5 are represented as merged in the current README and phase ledger; Phase 6 has three substantial, issue-scoped PRs with green CI check-runs. That does not yet satisfy the release gate.

Phase 7 is **not approved** because:
- Phase 0/WFA-001 repository governance is open. The live rulesets endpoint returned an empty array and `main` reports `protected: false`.
- WFA-033, WFA-003 and WFA-035 remain open PRs; there is no formal approval recorded on those PRs, and none is merged to `main`.
- The required `dev`/`prod` environment controls and secret-scanning/push-protection status are not verified by the connected repository interface.
- The plan role is currently unconfigured, so successful plan workflow runs have skipped credential setup and the Terraform plan. A skipped plan is not a reviewed plan.
- The Terraform in PR #92 is an interface-only skeleton; Checkov in PR #93 scans that skeleton, not concrete AWS resources. No claim of deployed-resource IAM validation is made.
- Runbook and cost language need final consistency checks before the release-readiness report can be approved.

This report records the current state and the remaining gate. It does not close WFA-001 or approve Phase 7 by itself.

## 2. Repository baseline

| Field | Observed value |
|---|---|
| Default branch | `main` |
| Audited commit | `221e05654c84c7d3053effd5c50ea5aae5e2cb0c` |
| Repository visibility | Public |
| `main` protected | No — GitHub branch API reports `protected: false` |
| Active repository rulesets | None returned by `/rulesets?per_page=100` |
| Phase 7 work item | [WFA-046 / issue #94](https://github.com/amit-cloudops-ai/workforce-analytics-platform/issues/94) |
| Phase 7 implementation PR | [PR #95](https://github.com/amit-cloudops-ai/workforce-analytics-platform/pull/95) |
| Release result | Not approved |

The current `main` commit has successful GitHub Actions jobs for `verify`, `terraform`, and `secrets`. The `pr-title` job was skipped because this was a push rather than a pull request. The `deploy` workflow completed in guarded mode; that is not evidence of an AWS deployment.

## 3. Phase status

| Phase | Current result | Evidence / remaining |
|---|---|---|
| 0 — Repository governance | **Blocked** | WFA-001 issue #2 remains open. `main` has no protection/ruleset. Environments, prod approval/tag policy, secret scanning and push protection require owner-side setup and evidence. |
| 1 — Specification / architecture | **Complete per roadmap** | WFA-005/#1, WFA-006/#42, WFA-007/#43 and WFA-041/#45 merged. |
| 2 — Data layer | **Complete per roadmap** | WFA-009/#52 and WFA-010/#60 merged; synthetic seed and Moto integrity/idempotency evidence recorded. |
| 3 — Analytics | **Complete per roadmap** | WFA-011–WFA-016, PRs #68–#73, merged; roadmap records golden analytics/risk outputs. |
| 4 — Backend APIs | **Complete per roadmap** | PR #77, merge commit `600e4a4a33fa3922f6c8f54a048f9c22402d1c4a`; six read-only API routes and auth/contract work merged. |
| 5 — Frontend | **Complete per roadmap** | PRs #78–#83 merged; Executive Signal SPA, Cognito PKCE client flow, views/charts, org chart, system-health widget and mock mode are in `main`. |
| 6 — Testing/security/reliability | **In review; not closed** | PRs #86, #92 and #93 have successful checks on their current heads but are unapproved/unmerged. WFA-001 dependency is unresolved. Details below. |
| 7 — GitHub release readiness | **Blocked / not approved** | Depends on closure of Phases 0–6, reviewed/merged PRs, active governance, and approved report. |
| 8 — AWS account/cost readiness | **Deferred** | Must start only after Phase 7 approval. |
| 9 — Infrastructure as Code | **Deferred** | Concrete AWS resource modules and plans are later-phase work. |
| 10 — CI/CD deployment | **Deferred** | No live deployment evidence. |
| 11 — Production verification/release | **Deferred** | No production smoke test, game day or v1.0.0 release evidence. |

**Phase-boundary note:** The canonical backlog places WFA-025 (health-snapshot Lambda), WFA-008/WFA-017/WFA-018/WFA-023/WFA-032/WFA-034 resource modules and smoke/game-day work in Phases 9–11. Some broader language in the Phase 6 exit checklist mentions all five resource-backed Lambda handlers, Terraform modules and smoke artefacts. Those statements conflict with the phase-assigned work items. Do not pull Phase 9 resource implementation forward into Phase 6 to satisfy a contradictory checklist. Reconcile the roadmap wording with the canonical backlog in a separately scoped change before final approval.

## 4. Phase 6 pull request evidence

| Work item / PR | Head ref and SHA | State | Current checks |
|---|---|---|---|
| [WFA-033 / PR #86](https://github.com/amit-cloudops-ai/workforce-analytics-platform/pull/86) | `wfa-33-accessibility-responsive` — `8a169af851a989e5cbd208f3e6726ea09d081ecc` | Open, ready for review; no formal approval | `terraform`, `verify`, `secrets`, `pr-title`: success |
| [WFA-003 / PR #92](https://github.com/amit-cloudops-ai/workforce-analytics-platform/pull/92) | `wfa-003-terraform-root-contract` — `e8b137c325b107f5ed95c9b9bc6ae0cbfd04068a` | Open, draft; no formal approval | `secrets`, `verify`, `pr-title`, `terraform`, `plan`: success (plan skipped because optional role absent) |
| [WFA-035 / PR #93](https://github.com/amit-cloudops-ai/workforce-analytics-platform/pull/93) | `wfa-35-security-hardening-stacked` — `66b7f0b8a8facca79eae20efa5f7bbea56249377` | Open, draft; no formal approval | `security-policy`, `secrets`, `pr-title`, `terraform`, `frontend-accessibility`, `verify`, `plan`: success (plan skipped because optional role absent) |

### WFA-033 — accessibility

The PR contains frontend-only work: mobile drawer keyboard/focus behaviour, focus restoration, labelled scroll regions, focus visibility, responsive refinements, organisation-chart controls and browser/source tests. The PR records Lighthouse Accessibility **100/100** at 360×800 and Playwright browser coverage. CI's current four jobs pass. This is useful evidence, but the PR has not been approved or merged, so WFA-033 remains open.

### WFA-003 — Terraform contract

PR #92 adds dev/prod roots, provider pinning and six child-module interface contracts. It is explicitly **interface-only**: module READMEs state that the modules create no AWS resources. The optional plan job did not obtain credentials or execute Terraform plan. Terraform format and backend-disabled validation checks pass. No remote state was initialized and no AWS calls were made.

### WFA-035 — security hardening

PR #93 adds custom OIDC plan/dev/prod policy JSON, five Lambda execution policies, a Scheduler role policy, policy tests and Checkov/Gitleaks CI integration. Its current seven CI jobs pass. The custom policy documents have not been attached to roles or tested against actual AWS resources/permissions; no such roles exist in the current workflow setup. Checkov's two passed checks apply to the interface-only Terraform skeleton, not future concrete modules.

The PR updates `.github/workflows/ci.yml` to immutable action SHAs. The existing `.github/workflows/plan.yml` remains outside PR #93's allowed path scope and must be addressed under a separately scoped issue before enabling any plan role: the workflow requests `id-token: write` for pull-request events and lacks a same-repository-head guard. Do not configure `AWS_ROLE_ARN_PLAN` until the plan workflow has a reviewed fork boundary and the trust policy is exact.

## 5. Governance gate — WFA-001

Live repository evidence on 2026-12-06:
- Branch API for `main`: `protected: false`.
- Rulesets API: empty list; no active `protect-main` ruleset returned.
- `dev` and `prod` environments and their reviewer/tag rules: not verifiable through the connected GitHub actions.
- Secret scanning and push protection: not verifiable through the connected GitHub actions.
- Custom WFA labels and Phase 0–11 milestones: current labels endpoint returned only GitHub default labels; the repository's metadata sync script is merged but has not yet been run against the live repository.

### Owner-side completion checklist

1. In GitHub **Settings → Rules → Rulesets**, create an **Active** `protect-main` ruleset targeted to `main`. Require PRs, one approving review from someone other than the author, dismissal of stale approvals, conversation resolution and the required CI check names. Block force pushes and branch deletion. Keep Code Owner approval disabled while the project lead owns every path.
2. In **Settings → Environments**, create `dev` and `prod`. Configure `prod` to require an independent reviewer, prevent self-review where the GitHub plan supports it, and permit only `v*` tags. No AWS role variables are needed for Phase 7.
3. In **Settings → Code security**, enable secret scanning and push protection if available for the repository's current plan.
4. Capture screenshots of the active ruleset, both environments and code-security settings; attach them to WFA-001's evidence/PR and update `docs/09-bootstrap-console-guide.md` in WFA-001's allowed scope.
5. After WFA-043/#49 and WFA-044/#51 have merged (they have), run `gh auth login`, then first run `python3 scripts/create_github_issues.py --repo amit-cloudops-ai/workforce-analytics-platform` as a dry run. Review the proposed 12 milestones and labels carefully. Only then run the command again with `--apply` to synchronize labels/milestones and existing WFA issue/PR metadata. Do not run `--apply` until the dry-run plan is inspected.
6. Refresh the GitHub evidence and close WFA-001 only after every acceptance criterion is met. Do not configure AWS OIDC roles, create AWS resources, or add `AWS_ROLE_ARN_*` variables as part of WFA-001/Phase 7.

## 6. Documentation findings to resolve before sign-off

- The former `docs/13-phase-0-audit.md` contained stale claims that Phases 4 and 5 were not started; WFA-046 updates that audit on its PR branch. Merge that correction before using the document as current release evidence.
- `docs/TEAM_BRIEF.md` is also reconciled in WFA-046's PR branch; its new Phase 4–7 entries must merge before it becomes the main-branch status source.
- `docs/11-runbook.md` includes `make seed ENV=dev`, whereas the Makefile's `seed` target is local-only (`python data/seed.py --dry-run`) and does not accept an environment argument. Also, the runbook has not been tested against a deployed environment.
- `docs/12-definition-of-done.md` still says `Billing shows $0`, inconsistent with the accepted project charter and `docs/08-free-tier-guardrails.md` which say $0 is a target, not a guarantee. This production checklist needs a scoped clarification before final release.
- The Phase 6 roadmap exit checklist and phase-assigned backlog conflict over resource-backed Lambda handlers, concrete Terraform modules and smoke artefacts. Do not implement Phase 9 resources early; clarify the gate definition with the project lead before approval.

## 7. Explicitly deferred work

| Work | Correct phase | Status |
|---|---|---|
| AWS account eligibility, plan/credits, MFA, budgets, state bucket and OIDC role creation | Phase 8 / WFA-002 | Not started; blocked by Phase 7 |
| Concrete DynamoDB/Lambda/Cognito/API/CloudFront/SNS/CloudWatch Terraform resources | Phase 9 / WFA-008, WFA-017, WFA-018, WFA-023, WFA-025, WFA-032, WFA-034 | Not started |
| OIDC deployment and reviewed dev plan/apply | Phase 10 / WFA-004 | Not started |
| Live smoke tests, game day, recovery verification, release v1.0.0 | Phase 11 / WFA-036–WFA-040 | Not started |

## 8. Final sign-off rule

Phase 7 may be approved only after:
- WFA-001 governance settings and evidence are complete.
- The Phase 6 PR stack (#86, #92, #93) has completed formal review and merged bottom-up, with all required CI checks green.
- Any additional Phase 6 findings within approved scope are resolved or formally accepted as exceptions.
- The Phase 6 versus Phase 9 checklist conflict is reconciled without pulling AWS resource creation forward.
- Roadmap, audit, brief, runbook and Definition of Done references are internally consistent.
- The release-readiness report is reviewed and explicitly approved by the project lead.

Until then the disposition remains **NOT APPROVED — BLOCKED**. Phase 7 approval is not production readiness and does not imply an AWS deployment.
