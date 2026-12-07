# 16. Dev operations: load data, test, demo, tear down

All commands run from the repository root with your AWS admin session. Region is `ap-south-1`.

## One-time local setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
```

## After the first successful deploy

```bash
python3 scripts/load_seed.py dev      # loads synthetic data and runs the aggregator
bash scripts/create_users.sh dev      # three demo users; you choose the password
bash scripts/smoke.sh dev             # must end with "SMOKE: PASS"
```

| Demo user | Group | Expected |
|---|---|---|
| `hr.admin@example.com` | `HR_Admin` | full dashboard |
| `leadership@example.com` | `Leadership` | full dashboard |
| `nogroup@example.com` | none | "Access not available", API 403 |

Dev alone allows `ADMIN_USER_PASSWORD_AUTH`, which needs AWS admin credentials; the smoke test uses it to get tokens. Prod does not.

## Before the mentor review

Reload with the current date, otherwise the newest month on the charts is empty:

```bash
python3 scripts/load_seed.py dev --replace
bash scripts/smoke.sh dev
```

The health widget covers the last 60 minutes and is filled every 15 minutes, so open the dashboard a few times at least 20 minutes before the demo.

## Teardown (after the review, with the owner's explicit approval)

This permanently deletes the data and resources. Take screenshots and evidence first. The AWS account holds other projects: only touch names starting with `wfa-`.

1. Stop automatic deploys, so a push cannot recreate anything:
   `gh workflow disable deploy`
2. Empty the versioned frontend bucket:
   ```bash
   BUCKET="wfa-dev-$(aws sts get-caller-identity --query Account --output text)-frontend"
   python3 -c "import boto3,sys; boto3.resource('s3').Bucket(sys.argv[1]).object_versions.delete()" "$BUCKET"
   ```
3. Review, then destroy the environment:
   ```bash
   bash scripts/package.sh
   terraform -chdir=infra/envs/dev init
   terraform -chdir=infra/envs/dev plan -destroy -out=destroy.tfplan   # every resource must be wfa-dev
   terraform -chdir=infra/envs/dev apply destroy.tfplan
   ```
   If prod was deployed, first set Cognito deletion protection to inactive on `wfa-prod-users`, then repeat steps 2 and 3 for prod.
4. Remove the bootstrap resources:
   - IAM roles `wfa-github-deploy-dev`, `wfa-github-deploy-prod`, `wfa-github-plan` (detach policies first) and the `wfa-phase8-*` policies.
   - Budget `wfa-monthly-15usd`.
   - State bucket `wfa-tfstate-workforce-analytics-ap-south-1` (delete all object versions, then the bucket). Do this last.
   - The GitHub OIDC provider only if no other IAM role trusts it.
5. Confirm nothing is left, then check Billing a few days later:
   ```bash
   aws resourcegroupstaggingapi get-resources --region ap-south-1 \
     --tag-filters Key=Project,Values=workforce-analytics-platform
   ```
   The tagging API can list deleted resources for a short while; open each remaining ARN to confirm.
