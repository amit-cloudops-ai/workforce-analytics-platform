# 09. One-time bootstrap (AWS Console + GitHub UI)

Workstream A owner uses this guide as a gated checklist. Region target: **ap-south-1 (Mumbai)**, subject to the Phase 8 eligibility review.

> **Execution gate:** Parts 1–3 are WFA-002 / Phase 8 and must not be executed before the Phase 7 release-readiness approval and completion of WFA-035's Phase 6 least-privilege policy design. Part 4 is WFA-001 / Phase 0 GitHub governance only. Part 5 applies only after a later approved dev deployment. Do not create AWS resources, IAM roles, state buckets, credentials or Actions role variables during Phase 0 or Phase 1. The repository is already public; do not change its visibility as part of this checklist.

## Phase 8 execution decision — 2026-12-07

This section is the approved fast path and supersedes the older full-account-inventory prerequisite below.

- **Scope:** Mumbai only. Do not wait for an 18-region inventory and do not delete unrelated account resources. No cleanup is required to create the project backend or OIDC trust.
- **Capacity guardrail for Phase 9:** keep dev and prod available concurrently with **11 RCU / 11 WCU per environment**, for an account-wide project total of **22 RCU / 22 WCU**. This leaves 3 units of headroom against the 25/25 DynamoDB free-tier throughput allowance. PR #108 must be updated to this allocation before merge. Eligibility and other account usage still affect the bill.
- **Cost alert:** create a **$15/month soft budget alert**, with 50% actual, 100% actual and 100% forecast notifications. This is an alert, not a spending cap. Compute, API requests, data transfer, CloudFront and storage remain usage-dependent.
- **Bootstrap:** after confirming the authenticated CLI session is the intended target, run from the repository root:
  `ALERT_EMAIL='your-billing-email@example.com' bash infra/bootstrap/phase8-bootstrap.sh`
  The script provisions the versioned/encrypted/private S3 state bucket, GitHub OIDC provider, three narrowly scoped roles using the reviewed policy files, the budget alert, and repository Actions variables when GitHub CLI authentication is available. It fails on AWS API errors; it does not deploy application resources.
- **Root MFA:** the script reports the account-level root MFA state. If it is not enabled, enable MFA from the AWS root-user Security credentials page; the IAM user session cannot enable root MFA.
- **Backend verification:** run `terraform -chdir=infra/envs/dev init -reconfigure` and `terraform -chdir=infra/envs/prod init -reconfigure` only after the bucket is created. Confirm both initialize successfully before marking the backend complete.
- **GitHub variables:** if GitHub CLI is unavailable, add `AWS_ROLE_ARN_DEV`, `AWS_ROLE_ARN_PROD` and `AWS_ROLE_ARN_PLAN` under repository Settings → Secrets and variables → Actions → Variables. These are role ARNs, not secrets.

## AWS account evidence — refresh required before execution

- Do not select, identify or assume an AWS account in this repository. The project owner must choose the target account outside source control and verify it with an authenticated AWS identity check immediately before any AWS operation.
- Account plan, Free Tier eligibility, remaining credits, expiry, MFA status, current spend, forecast and budgets are intentionally not recorded here. Re-check them in the selected account and retain the evidence privately.
- Target deployment region: **ap-south-1 (Mumbai)**, subject to current service eligibility and pricing validation.
- Terraform state bucket `wfa-tfstate-workforce-analytics-ap-south-1`: **not yet provisioned; confirm global name availability before creation**.
- GitHub OIDC roles `wfa-github-deploy-dev`, `wfa-github-deploy-prod` and `wfa-github-plan`: **not yet provisioned**. Inspect existing identity providers and roles in the selected account before creating anything.
- Historical cleanup notes are not a current inventory. Re-inventory all enabled regions and verify ownership, tags, dependencies and alarm actions before deleting any resource.
- No Workforce Analytics application deployment should be assumed from this document. Verify actual resources in the selected account before proceeding.

## Part 1: AWS account safety (10 min)
- [ ] **Billing and Cost Management → Free Tier:** verify plan type and expiry privately. Do not commit or post account billing, credit or identity details in the repository or project channel.
- [ ] **Root user:** IAM → *Security credentials* → enable MFA on root. Stop using root after this.
- [ ] **Admin identity:** Prefer IAM Identity Center with MFA and a time-bound administrator permission set for the bootstrap session. If Identity Center is unavailable, use an existing MFA-protected administrative role. Do not create a long-lived IAM user with permanent `AdministratorAccess`; use temporary elevated access only when required and remove/reduce it after bootstrap.
- [ ] **Budget alert:** The Phase 8 bootstrap creates a **$15/month** project budget alert with 50% actual, 100% actual and 100% forecast notifications. Do not create a second project budget manually unless the existing budget configuration has been reviewed. Budgets are alerts, not hard spending caps.
- [ ] **Billing preferences:** enable *Free Tier usage alerts* and *CloudWatch billing alerts* to your email.

## Part 2: Terraform state bucket
- [ ] S3 → Create bucket → name `wfa-tfstate-workforce-analytics-ap-south-1` (if taken, choose a globally unique project-neutral name and update both backend configs and all three GitHub OIDC policy documents) → region ap-south-1 → **Block all public access: ON** → **Bucket Versioning: Enable** → default encryption SSE-S3.

## Part 3: GitHub → AWS trust (OIDC)
- [ ] IAM → Identity providers → *Add provider* → OpenID Connect → Provider URL `https://token.actions.githubusercontent.com` → Audience `sts.amazonaws.com` → Add.
- [ ] IAM → Roles → *Create role* → *Web identity* → Identity provider `token.actions.githubusercontent.com` → Audience `sts.amazonaws.com` → GitHub organization `amit-cloudops-ai` → Repository `workforce-analytics-platform` → Next.
  - Role 1: name **`wfa-github-deploy-dev`**; attach the reviewed custom dev deployment policy defined by WFA-035 under `infra/policies/`. It must include only the project-specific service actions needed for the Phase 9 dev stack plus the `dev/terraform.tfstate` state/lock objects.
  - Role 2: name **`wfa-github-deploy-prod`**; attach the reviewed custom prod deployment policy defined by WFA-035 under `infra/policies/`. It must scope resources to the prod environment and `prod/terraform.tfstate` state/lock objects.
  - Role 3 (optional, enables PR plans): name **`wfa-github-plan`**; attach the custom plan policy defined by WFA-035. It may read the state and the resource metadata required for Terraform plans but must not create, update or delete application resources.
  - **Policy files to attach:** dev = `infra/policies/github-oidc-dev.json`; prod = `infra/policies/github-oidc-prod.json`; plan = `infra/policies/github-oidc-plan.json`. Do not attach any policy to a role until WFA-035 has merged and the policy files have been reviewed against the final Terraform module actions.
  - The plan role is dev-only: it can read `dev/terraform.tfstate` and may write/delete only `dev/terraform.tfstate.tflock` for native S3 state locking. It cannot write state or application resources. The prod role cannot access the dev state key, and vice versa.
  - Lambda execution policies are separate per function: `lambda-aggregator.json`, `lambda-health-snapshot.json`, `lambda-api-metrics.json`, `lambda-api-attrition.json`, and `lambda-api-org.json`. The Scheduler target role uses `scheduler-execution.json` and is passed only to `scheduler.amazonaws.com`; its only permission is invoking the two named scheduled Lambda functions.
  - **WFA-035 is a Phase 6 prerequisite and must be complete before WFA-002. Do not attach `AdministratorAccess` or the AWS-managed `ReadOnlyAccess` policy.** The five Lambda execution roles are the only roles passed to `lambda.amazonaws.com`; the separate Scheduler execution role is passed only to `scheduler.amazonaws.com`. Resource-level wildcards are WFA-prefix scoped; each `Resource: "*"` exception is documented and condition-scoped where AWS supports it.
- [ ] For each role: IAM → Roles → open role → *Trust relationships* → *Edit trust policy* → in the `Condition`, set the `token.actions.githubusercontent.com:sub` value (and keep `:aud` = `sts.amazonaws.com`):

| Role | Immutable `sub` pattern |
|---|---|
| `wfa-github-deploy-dev` | `repo:<owner-login>@<owner-id>/<repo-name>@<repo-id>:environment:dev` |
| `wfa-github-deploy-prod` | `repo:<owner-login>@<owner-id>/<repo-name>@<repo-id>:environment:prod` |
| `wfa-github-plan` | `repo:<owner-login>@<owner-id>/<repo-name>@<repo-id>:pull_request` |

  GitHub Actions now emits immutable owner/repository IDs in the OIDC `sub` claim. The bootstrap resolves those IDs from the GitHub repository API at runtime; do not copy the old name-only subject format. Use `StringEquals` for `aud` and `sub`. Do **not** use wildcards for `sub`.
- [ ] Copy each role's ARN (role page → ARN).
- [ ] **WFA-002 only, after Phase 7 approval and after the OIDC roles exist:** Settings → Secrets and variables → Actions → **Variables** tab (not Secrets):
  - `AWS_ROLE_ARN_DEV` = ARN of `wfa-github-deploy-dev`
  - `AWS_ROLE_ARN_PROD` = ARN of `wfa-github-deploy-prod`
  - `AWS_ROLE_ARN_PLAN` = ARN of `wfa-github-plan` (if created)
  - Add `WFA_ALERT_EMAIL` under the **Secrets** tab using the alert address supplied to the bootstrap. The script does this automatically when GitHub CLI authentication is available; the deploy workflow uses it for the optional SNS email subscription.
  - These are not WFA-001 acceptance criteria. Do not create placeholder values or AWS credentials.

## Part 4: GitHub repository settings
- [x] `protect-main` is active for `main`; it requires pull requests, nine required checks, conversation resolution and linear history, blocks force pushes/deletions, and has no bypass actors. Under the project lead's explicitly approved single-maintainer exception (2026-12-06), do not require an independent approving review: the project lead is the sole approver and merger. Keep Code Owner review disabled while all paths are owned by the project lead.
- [ ] Settings → General → Pull Requests → allow **squash merging** only; auto-delete head branches.
- [x] GitHub Environments `dev` and `prod` exist. `prod` requires manual project-lead approval and is restricted to `v*` tags; self-review prevention is disabled under the approved single-maintainer exception. Production still requires an explicit manual approval; the same sole maintainer may initiate and approve it.
- [x] Dependency graph, Dependabot alerts/security updates, secret scanning and push protection are enabled.
- [x] Metadata sync was dry-run reviewed and applied successfully for the 41-item backlog; canonical labels and Phase 0–11 milestones are present.

## Part 5: After first successful deploy to dev (Workstream A)
- [ ] **Cognito users:** Cognito → User pools → `wfa-dev-users` → *Users* → Create user (email + temporary password) for: an HR admin, a leader, and a no-group user (for the 403 test). Then *Groups* → `HR_Admin` / `Leadership` → *Add user to group*.
- [ ] **SNS:** SNS → Topics → `wfa-dev-alerts` → Subscriptions → confirm the email subscription (click the link in the email).
- [ ] **Smoke test:** see `scripts/smoke.sh` once WFA-037 is done.
- [ ] Repeat Cognito/SNS steps for `prod` after the first prod release.

## Naming reference (pre-filled)
| Thing | dev | prod |
|---|---|---|
| Resource prefix | `wfa-dev-` | `wfa-prod-` |
| Cognito hosted-UI domain prefix | `wfa-dev-amit-cloudops` | `wfa-prod-amit-cloudops` |
| Terraform state key | `dev/terraform.tfstate` | `prod/terraform.tfstate` |
| GitHub Environment | `dev` | `prod` |
---

## Historical repository governance audit — 2026-12-05 (superseded)

The following was the pre-configuration snapshot. Its blocked/unprotected findings are historical and are superseded by the 2026-12-07 owner-side verification recorded above and in `docs/14-phase-7-release-readiness.md`.

### Verified
- Repository visibility: **Public**.
- Branch inventory at this refresh: 15 branches (main plus 14 work branches). The GitHub branches endpoint reports every listed branch, including main, as `protected: false`.
- Repository rulesets endpoint returned an empty list; no active protect-main ruleset is configured.
- main is the default branch.
- .github/CODEOWNERS currently assigns all paths to @amit-cloudops-ai; workstream assignment is optional for the single-maintainer delivery plan.

### Not verifiable through the connected GitHub interface
- GitHub Environments dev and prod, their protection rules, and environment variables.
- Secret scanning and push protection settings.
- Whether all expected CI check names have completed successfully at least once.

### Historical manual actions (completed 2026-12-07)
1. Collaborator permissions are not a WFA-001 acceptance criterion; proceed in single-maintainer mode.
2. Create and activate the protect-main ruleset exactly as specified in Part 4.
3. Create dev and prod environments; require manual project-lead approval for prod, disable self-review prevention under the recorded single-maintainer exception, and restrict deployment tags to v*.
4. Enable secret scanning and push protection.
5. WFA-001 does not require AWS role variables. Create the `AWS_ROLE_ARN_*` Actions variables only under WFA-002, after Phase 7 approval and after the corresponding OIDC roles exist. Do not add credentials or placeholder ARNs.
6. After WFA-043 and WFA-044 merge, run `gh auth login`, then `python3 scripts/create_github_issues.py --repo amit-cloudops-ai/workforce-analytics-platform` as a dry run. Inspect the output, then run with `--apply` to create the canonical labels/milestones and sync existing WFA issues and PRs. Do not run the main-branch version before both PRs merge.
7. Capture screenshots of the ruleset, environments and security settings in the WFA-001 evidence.
8. WFA-043 and WFA-044 are merged. Run the WFA-043 sync script in dry-run mode, review the proposed 12 milestones/required labels, then apply it. The labels endpoint currently exposes only GitHub's default labels; no custom WFA labels are present.

**Historical status as of 2026-12-05: BLOCKED / NOT COMPLETE.** This status was superseded on 2026-12-07 when the owner-side ruleset, environments, security controls and metadata sync were verified and WFA-001 / issue #2 was closed. No AWS roles or application infrastructure are implied by this repository-governance completion.
## WFA-047 — Terraform plan workflow fork boundary (Phase 6)

The plan workflow now has two separate jobs:

- `policy-check` runs with `contents: read` only. It checks the fork guard, permission placement, missing-role no-op and full immutable commit pins. It can run for fork PRs because it does not receive OIDC permissions.
- `plan` is guarded by `github.event.pull_request.head.repo.full_name == github.repository`. Only that same-repository job receives `id-token: write`, at job scope. It skips credential setup and Terraform plan while `AWS_ROLE_ARN_PLAN` is unset.

All third-party actions in `.github/workflows/plan.yml` are pinned to full commit SHAs. The plan role remains optional and is not configured in Phase 6. Do not create roles, set role variables, initialise remote state or run a plan until the Phase 8/9 gates permit it.

**Verification boundary:** CI's workflow-policy job proves the static guard and pinning contract. It does not prove the live AWS OIDC trust policy; that is verified when the optional role is created in Phase 8.


## WFA-048 — Deployment workflow security boundary (Phase 6)

The deployment workflow has no pull-request trigger. OIDC permission is now job-scoped to the deployment job, rather than granted to every workflow context. All third-party actions are pinned to immutable commit SHAs.

The deployment job retains its existing controls: GitHub Environment selection, a `v*` tag guard for production, and a fail-closed no-op when the target environment's `AWS_ROLE_ARN_*` variable is absent. The CI regression job checks those properties without receiving OIDC permissions and without calling AWS.

This change does not create roles or set role variables. Live AWS OIDC trust-policy verification remains a Phase 8 prerequisite; GitHub environment rules were verified under Phase 7.


## WFA-050 — Python dependency and SAST checks (Phase 6)

CI runs two additional no-AWS security jobs:

- `dependency-audit` installs pinned `pip-audit==2.10.1` and audits `requirements-dev.txt` for known Python dependency vulnerabilities.
- `python-sast` installs pinned `bandit==1.9.4` and scans `services/`, `data/` and `scripts/` for medium/high Python security findings.

Both jobs run on pull requests and pushes to `main` with `contents: read` only. They do not receive OIDC permissions or AWS credentials.

**Scope limits:** the repository has no npm package manifest/lockfile; frontend libraries are loaded from CDN with pinned versions and SRI hashes. This scan does not audit those remote CDN assets or replace Phase 9 plan-based IAM review.
