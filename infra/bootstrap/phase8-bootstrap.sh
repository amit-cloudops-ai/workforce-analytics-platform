#!/usr/bin/env bash
# Phase 8 bootstrap: Mumbai S3 state backend, GitHub OIDC roles and cost alert.
# Run from the repository root with an MFA-authenticated AWS CLI session.
set -Eeuo pipefail

REGION="ap-south-1"
BUCKET="wfa-tfstate-workforce-analytics-ap-south-1"
REPO="amit-cloudops-ai/workforce-analytics-platform"
OIDC_URL="token.actions.githubusercontent.com"
OIDC_ARN=""
ALERT_EMAIL="${ALERT_EMAIL:-}"

command -v aws >/dev/null || { echo "AWS CLI is required"; exit 1; }
command -v python3 >/dev/null || { echo "Python 3 is required"; exit 1; }
[[ -n "$ALERT_EMAIL" ]] || { echo "Set ALERT_EMAIL to the billing-alert recipient, then rerun."; exit 1; }
[[ -f infra/policies/github-oidc-dev.json && -f infra/policies/github-oidc-prod.json && -f infra/policies/github-oidc-plan.json ]] || {
  echo "Run this script from the repository root on the current main branch."; exit 1;
}

ACCOUNT="$(aws sts get-caller-identity --query Account --output text)"
CALLER="$(aws sts get-caller-identity --query Arn --output text)"
echo "Authenticated caller: $CALLER"
echo "Target region: $REGION"

# Root MFA is an account-level safety control. Report it; root MFA itself must be
# enabled by the account root user in the AWS Console if this reports 0.
if MFA="$(aws iam get-account-summary --query 'SummaryMap.AccountMFAEnabled' --output text 2>/dev/null)"; then
  if [[ "$MFA" != "1" ]]; then
    echo "WARNING: root MFA is not verified as enabled. Enable it in IAM > Security credentials."
  else
    echo "Root MFA: enabled"
  fi
else
  echo "WARNING: unable to read root MFA status with this IAM identity."
fi

# 1) S3 remote state bucket. Fail closed if the global bucket name is owned elsewhere.
if ! aws s3api head-bucket --bucket "$BUCKET" >/dev/null 2>&1; then
  echo "Creating Terraform state bucket: $BUCKET"
  aws s3api create-bucket --bucket "$BUCKET" --region "$REGION" \
    --create-bucket-configuration "LocationConstraint=$REGION"
else
  LOCATION="$(aws s3api get-bucket-location --bucket "$BUCKET" --query LocationConstraint --output text)"
  [[ "$LOCATION" == "$REGION" ]] || { echo "Existing bucket is not in $REGION (location=$LOCATION). Stop."; exit 1; }
  echo "State bucket already exists in $REGION; applying required controls."
fi

aws s3api put-public-access-block --bucket "$BUCKET" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
aws s3api put-bucket-ownership-controls --bucket "$BUCKET" --ownership-controls 'Rules=[{ObjectOwnership=BucketOwnerEnforced}]'
aws s3api put-bucket-versioning --bucket "$BUCKET" --versioning-configuration Status=Enabled
aws s3api put-bucket-encryption --bucket "$BUCKET" --server-side-encryption-configuration \
  '{"Rules":[{"ApplyServerSideEncryptionByDefault":{"SSEAlgorithm":"AES256"}}]}'
cat > /tmp/wfa-state-bucket-policy.json <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "DenyInsecureTransport",
    "Effect": "Deny",
    "Principal": "*",
    "Action": "s3:*",
    "Resource": ["arn:aws:s3:::$BUCKET", "arn:aws:s3:::$BUCKET/*"],
    "Condition": {"Bool": {"aws:SecureTransport": "false"}}
  }]
}
EOF
aws s3api put-bucket-policy --bucket "$BUCKET" --policy file:///tmp/wfa-state-bucket-policy.json
echo "Terraform state bucket controls: applied"

# 2) GitHub Actions OIDC provider.
OIDC_ARN="arn:aws:iam::$ACCOUNT:oidc-provider/$OIDC_URL"
if ! aws iam get-open-id-connect-provider --open-id-connect-provider-arn "$OIDC_ARN" >/dev/null 2>&1; then
  aws iam create-open-id-connect-provider --url "https://$OIDC_URL" \
    --client-id-list sts.amazonaws.com \
    --thumbprint-list 6938fd4d98bab03faadb97b34396831e3780aea1
fi
echo "GitHub OIDC provider verified: $OIDC_ARN"

# 3) Create/update exact-subject trust and attach the reviewed policies.
# IAM managed policies have a 6,144-character limit; split each source document
# into attachable managed policies (rather than oversized inline role policies).
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK" /tmp/wfa-state-bucket-policy.json' EXIT

make_trust() {
  local subject="$1" file="$2"
  cat > "$file" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Principal": {"Federated": "$OIDC_ARN"},
    "Action": "sts:AssumeRoleWithWebIdentity",
    "Condition": {
      "StringEquals": {
        "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
        "token.actions.githubusercontent.com:sub": "$subject"
      }
    }
  }]
}
EOF
}

ensure_role() {
  local role="$1" env="$2" subject="$3" policy_file="$4"
  local trust="$WORK/$role-trust.json" split_dir="$WORK/$role-policies"
  make_trust "$subject" "$trust"

  if aws iam get-role --role-name "$role" >/dev/null 2>&1; then
    aws iam update-assume-role-policy --role-name "$role" --policy-document "file://$trust"
  else
    aws iam create-role --role-name "$role" --assume-role-policy-document "file://$trust" --description "Workforce Analytics GitHub Actions $env role" --tags Key=Project,Value=workforce-analytics-platform Key=Env,Value="$env" Key=ManagedBy,Value=bootstrap
  fi

  mkdir -p "$split_dir"
  python3 - "$policy_file" "$split_dir" "$ACCOUNT" <<'PY'
import json, pathlib, sys
source, outdir, account = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
doc = json.loads(source.read_text().replace("__ACCOUNT_ID__", account))
groups, current = [], []
for statement in doc.get("Statement", []):
    candidate = {"Version": doc.get("Version", "2012-10-17"), "Statement": current + [statement]}
    if len(json.dumps(candidate, separators=(",", ":"))) > 5500:
        if not current:
            raise SystemExit("A single IAM statement exceeds the safe managed-policy size.")
        groups.append(current)
        current = [statement]
    else:
        current.append(statement)
if current:
    groups.append(current)
for index, group in enumerate(groups, 1):
    (outdir / f"{index:02d}.json").write_text(json.dumps({"Version": doc.get("Version", "2012-10-17"), "Statement": group}, separators=(",", ":")))
print(f"Created {len(groups)} policy parts for {source.name} (account-scoped)")
PY

  local index=0 file policy_name policy_arn version
  for file in "$split_dir"/*.json; do
    [[ -f "$file" ]] || continue
    index=$((index + 1))
    policy_name="wfa-phase8-$role-$index"
    policy_arn="$(aws iam list-policies --scope Local --query "Policies[?PolicyName=='$policy_name'].Arn | [0]" --output text)"
    if [[ -z "$policy_arn" || "$policy_arn" == "None" ]]; then
      policy_arn="$(aws iam create-policy --policy-name "$policy_name" --description "WFA Phase 8 $env deployment permissions part $index" --policy-document "file://$file" --query Policy.Arn --output text)"
    else
      while IFS= read -r version; do
        [[ -n "$version" ]] && aws iam delete-policy-version --policy-arn "$policy_arn" --version-id "$version"
      done < <(aws iam list-policy-versions --policy-arn "$policy_arn" --query 'Versions[?IsDefaultVersion==\`false\`].VersionId' --output text | tr '\t' '\n')
      aws iam create-policy-version --policy-arn "$policy_arn" --policy-document "file://$file" --set-as-default >/dev/null
    fi
    aws iam attach-role-policy --role-name "$role" --policy-arn "$policy_arn"
  done
  echo "Configured role: $role ($index managed policy parts)"
}

# GitHub now emits immutable repository subject claims. Resolve owner/repository
# numeric IDs at bootstrap time instead of committing or guessing those identifiers.
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  GITHUB_SUBJECT_PREFIX="$(gh api "repos/$REPO" --jq '"repo:" + .owner.login + "@" + (.owner.id|tostring) + "/" + .name + "@" + (.id|tostring)')"
else
  GITHUB_SUBJECT_PREFIX="$(python3 - "$REPO" <<'PY'
import json, sys, urllib.request
url = f"https://api.github.com/repos/{sys.argv[1]}"
request = urllib.request.Request(
    url,
    headers={
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    },
)
with urllib.request.urlopen(request, timeout=20) as response:
    repository = json.load(response)
print(
    f"repo:{repository['owner']['login']}@{repository['owner']['id']}/"
    f"{repository['name']}@{repository['id']}"
)
PY
)"
fi
[[ "$GITHUB_SUBJECT_PREFIX" == repo:* ]] || {
  echo "Unable to resolve GitHub immutable OIDC subject; stop before role updates."
  exit 1
}

ensure_role "wfa-github-deploy-dev" "dev" "${GITHUB_SUBJECT_PREFIX}:environment:dev" "infra/policies/github-oidc-dev.json"
ensure_role "wfa-github-deploy-prod" "prod" "${GITHUB_SUBJECT_PREFIX}:environment:prod" "infra/policies/github-oidc-prod.json"
ensure_role "wfa-github-plan" "dev" "${GITHUB_SUBJECT_PREFIX}:pull_request" "infra/policies/github-oidc-plan.json"

DEV_ARN="arn:aws:iam::$ACCOUNT:role/wfa-github-deploy-dev"
PROD_ARN="arn:aws:iam::$ACCOUNT:role/wfa-github-deploy-prod"
PLAN_ARN="arn:aws:iam::$ACCOUNT:role/wfa-github-plan"

# 4) Create a $15 monthly alert budget if it does not already exist.
# AWS Budgets notifications are alerts, not hard spending caps.
BUDGET_EXISTS="$(aws budgets describe-budgets --account-id "$ACCOUNT" \
  --query "length(Budgets[?BudgetName=='wfa-monthly-15usd'])" --output text 2>/dev/null || echo 0)"
if [[ "$BUDGET_EXISTS" == "0" ]]; then
  cat > "$WORK/budget.json" <<'EOF'
{
  "BudgetName": "wfa-monthly-15usd",
  "BudgetLimit": {"Amount": "15", "Unit": "USD"},
  "TimeUnit": "MONTHLY",
  "BudgetType": "COST"
}
EOF
  cat > "$WORK/budget-notifications.json" <<EOF
[
  {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":50,"ThresholdType":"PERCENTAGE"},"Subscribers":[{"SubscriptionType":"EMAIL","Address":"$ALERT_EMAIL"}]},
  {"Notification":{"NotificationType":"ACTUAL","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},"Subscribers":[{"SubscriptionType":"EMAIL","Address":"$ALERT_EMAIL"}]},
  {"Notification":{"NotificationType":"FORECASTED","ComparisonOperator":"GREATER_THAN","Threshold":100,"ThresholdType":"PERCENTAGE"},"Subscribers":[{"SubscriptionType":"EMAIL","Address":"$ALERT_EMAIL"}]}
]
EOF
  aws budgets create-budget --account-id "$ACCOUNT" --budget "file://$WORK/budget.json" \
    --notifications-with-subscribers "file://$WORK/budget-notifications.json"
else
  echo "Budget wfa-monthly-15usd already exists; leaving its settings unchanged."
fi

# 5) Publish role ARNs to repository variables when GitHub CLI is authenticated.
if command -v gh >/dev/null && gh auth status >/dev/null 2>&1; then
  gh variable set AWS_ROLE_ARN_DEV --body "$DEV_ARN" --repo "$REPO"
  gh variable set AWS_ROLE_ARN_PROD --body "$PROD_ARN" --repo "$REPO"
  gh variable set AWS_ROLE_ARN_PLAN --body "$PLAN_ARN" --repo "$REPO"
  gh secret set WFA_ALERT_EMAIL --body "$ALERT_EMAIL" --repo "$REPO"
  echo "GitHub Actions repository variables and WFA_ALERT_EMAIL secret configured."
else
  echo "Set these GitHub Actions repository Variables manually:"
  printf 'AWS_ROLE_ARN_DEV=%s\nAWS_ROLE_ARN_PROD=%s\nAWS_ROLE_ARN_PLAN=%s\n' "$DEV_ARN" "$PROD_ARN" "$PLAN_ARN"
  echo "Optionally add the supplied alert email as the Actions secret WFA_ALERT_EMAIL for SNS notifications."
fi

echo "Phase 8 bootstrap actions completed. Run the verification commands in docs/09-bootstrap-console-guide.md."
