# 09. One-time bootstrap (AWS Console + GitHub UI)

Workstream A owner uses this guide as a gated checklist. Region target: **ap-south-1 (Mumbai)**, subject to the Phase 8 eligibility review.

> **Execution gate:** Parts 1–3 are WFA-002 / Phase 8 and must not be executed before the Phase 7 release-readiness approval and completion of WFA-035's Phase 6 least-privilege policy design. Part 4 is WFA-001 / Phase 0 GitHub governance only. Part 5 applies only after a later approved dev deployment. Do not create AWS resources, IAM roles, state buckets, credentials or Actions role variables during Phase 0 or Phase 1. The repository is already public; do not change its visibility as part of this checklist.

## Part 1: AWS account safety (10 min)
- [ ] **Billing and Cost Management → Free Tier:** write down plan type and expiry date in the project channel.
- [ ] **Root user:** IAM → *Security credentials* → enable MFA on root. Stop using root after this.
- [ ] **Admin identity:** Prefer IAM Identity Center with MFA and a time-bound administrator permission set for the bootstrap session. If Identity Center is unavailable, use an existing MFA-protected administrative role. Do not create a long-lived IAM user with permanent `AdministratorAccess`; use temporary elevated access only when required and remove/reduce it after bootstrap.
- [ ] **Budgets:** Billing → Budgets → Create budget → *Customize (advanced)* → *Cost budget* → name `wfa-monthly-1usd`, monthly, **$1** → alerts at 50% actual, 100% actual, 100% forecast → your email.
- [ ] **Budgets (2nd, if available):** If the account offers the *Zero spend budget* template, create it and route alerts to your email. If unavailable, record the account limitation; retain the $1 actual/forecast budget alerts. Budgets are alerts, not hard spending caps.
- [ ] **Billing preferences:** enable *Free Tier usage alerts* and *CloudWatch billing alerts* to your email.

## Part 2: Terraform state bucket
- [ ] S3 → Create bucket → name `wfa-tfstate-amit-cloudops-ap-south-1` (if taken, append `-01` and update the S3 backend bucket value in `infra/envs/dev/versions.tf` and `infra/envs/prod/versions.tf`) → region ap-south-1 → **Block all public access: ON** → **Bucket Versioning: Enable** → default encryption SSE-S3.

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

| Role | `sub` value |
|---|---|
| `wfa-github-deploy-dev` | `repo:amit-cloudops-ai/workforce-analytics-platform:environment:dev` |
| `wfa-github-deploy-prod` | `repo:amit-cloudops-ai/workforce-analytics-platform:environment:prod` |
| `wfa-github-plan` | `repo:amit-cloudops-ai/workforce-analytics-platform:pull_request` |

  Use `StringEquals` for `aud` and `sub`. Do **not** use wildcards for `sub`.
- [ ] Copy each role's ARN (role page → ARN).
- [ ] **WFA-002 only, after Phase 7 approval and after the OIDC roles exist:** Settings → Secrets and variables → Actions → **Variables** tab (not Secrets):
  - `AWS_ROLE_ARN_DEV` = ARN of `wfa-github-deploy-dev`
  - `AWS_ROLE_ARN_PROD` = ARN of `wfa-github-deploy-prod`
  - `AWS_ROLE_ARN_PLAN` = ARN of `wfa-github-plan` (if created)
  - These are not WFA-001 acceptance criteria. Do not create placeholder values or AWS credentials.

## Part 4: GitHub repository settings
- [ ] Settings → Rules → Rulesets → *New branch ruleset* → name `protect-main` → target `main` → enforcement *Active* → enable: *Restrict deletions*, *Require a pull request before merging*, *Require conversation resolution*, *Require status checks to pass* (`pr-title`, `verify`, `terraform`, `secrets`), *Block force pushes and deletions*, and *Require linear history*. Under the project lead's explicitly approved single-maintainer exception (2026-12-06), do not require an independent approving review: Amit is the sole approver and merger. Keep Code Owner review disabled while all paths are owned by the project lead.
- [ ] Settings → General → Pull Requests → allow **squash merging** only; auto-delete head branches.
- [ ] Settings → Environments → New environment `dev` (no rules). New environment `prod` → *Required reviewers*: the project lead (Amit) → disable *Prevent self-review* under the approved single-maintainer exception → *Deployment branches and tags*: selected → add tag rule `v*`. Production still requires an explicit manual approval; the same sole maintainer may initiate and approve it.
- [ ] Settings → Code security → enable *Secret scanning* and *Push protection*.
- [ ] Repo → Issues → after WFA-043 and WFA-044 merge, run `python3 scripts/create_github_issues.py --repo amit-cloudops-ai/workforce-analytics-platform` as a dry run (needs `gh auth login`); inspect the plan, then add `--apply` to create the canonical labels/milestones and sync existing WFA issues and PRs.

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

## Repository governance audit — 2026-12-05

This section records repository-side evidence only. Do not tick the Part 4 boxes until each setting has been changed in GitHub and independently verified.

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

### Required manual actions to close WFA-001
1. Collaborator permissions are not a WFA-001 acceptance criterion; proceed in single-maintainer mode.
2. Create and activate the protect-main ruleset exactly as specified in Part 4.
3. Create dev and prod environments; require manual project-lead approval for prod, disable self-review prevention under the recorded single-maintainer exception, and restrict deployment tags to v*.
4. Enable secret scanning and push protection.
5. WFA-001 does not require AWS role variables. Create the `AWS_ROLE_ARN_*` Actions variables only under WFA-002, after Phase 7 approval and after the corresponding OIDC roles exist. Do not add credentials or placeholder ARNs.
6. After WFA-043 and WFA-044 merge, run `gh auth login`, then `python3 scripts/create_github_issues.py --repo amit-cloudops-ai/workforce-analytics-platform` as a dry run. Inspect the output, then run with `--apply` to create the canonical labels/milestones and sync existing WFA issues and PRs. Do not run the main-branch version before both PRs merge.
7. Capture screenshots of the ruleset, environments and security settings in the WFA-001 evidence.
8. WFA-043 and WFA-044 are merged. Run the WFA-043 sync script in dry-run mode, review the proposed 12 milestones/required labels, then apply it. The labels endpoint currently exposes only GitHub's default labels; no custom WFA labels are present.

**Status: BLOCKED / NOT COMPLETE.** The project lead has approved the single-maintainer governance exception; the remaining repository ruleset, environments, secret-scanning/push-protection settings, metadata sync and screenshots still require owner-side application. The connected GitHub tools available for this task can inspect repository metadata and create code/issue/PR changes, but do not expose repository-administration mutations for rulesets, environments or code-security settings. No GitHub setting is being represented as completed without evidence.
## WFA-047 — Terraform plan workflow fork boundary (Phase 6)

The plan workflow now has two separate jobs:

- `policy-check` runs with `contents: read` only. It checks the fork guard, permission placement, missing-role no-op and full immutable commit pins. It can run for fork PRs because it does not receive OIDC permissions.
- `plan` is guarded by `github.event.pull_request.head.repo.full_name == github.repository`. Only that same-repository job receives `id-token: write`, at job scope. It skips credential setup and Terraform plan while `AWS_ROLE_ARN_PLAN` is unset.

All third-party actions in `.github/workflows/plan.yml` are pinned to full commit SHAs. The plan role remains optional and is not configured in Phase 6. Do not create roles, set role variables, initialise remote state or run a plan until the Phase 8/9 gates permit it.

**Verification boundary:** CI's workflow-policy job proves the static guard and pinning contract. It does not prove the live AWS OIDC trust policy; that is verified when the optional role is created in Phase 8.


## WFA-048 — Deployment workflow security boundary (Phase 6)

The deployment workflow has no pull-request trigger. OIDC permission is now job-scoped to the deployment job, rather than granted to every workflow context. All third-party actions are pinned to immutable commit SHAs.

The deployment job retains its existing controls: GitHub Environment selection, a `v*` tag guard for production, and a fail-closed no-op when the target environment's `AWS_ROLE_ARN_*` variable is absent. The CI regression job checks those properties without receiving OIDC permissions and without calling AWS.

This change does not create roles or set role variables. Live trust-policy and environment-rule verification remain Phase 8/Phase 0 prerequisites.


## WFA-050 — Python dependency and SAST checks (Phase 6)

CI runs two additional no-AWS security jobs:

- `dependency-audit` installs pinned `pip-audit==2.10.1` and audits `requirements-dev.txt` for known Python dependency vulnerabilities.
- `python-sast` installs pinned `bandit==1.9.4` and scans `services/`, `data/` and `scripts/` for medium/high Python security findings.

Both jobs run on pull requests and pushes to `main` with `contents: read` only. They do not receive OIDC permissions or AWS credentials.

**Scope limits:** the repository has no npm package manifest/lockfile; frontend libraries are loaded from CDN with pinned versions and SRI hashes. This scan does not audit those remote CDN assets or replace Phase 9 plan-based IAM review.
