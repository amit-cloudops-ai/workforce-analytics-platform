#!/usr/bin/env bash
# Create the three demo users (HR admin, leadership, no group). Safe to re-run.
# Usage: scripts/create_users.sh <dev|prod>
# The shared password is read from WFA_DEMO_PASSWORD or prompted; it is never stored.
set -euo pipefail
ENV_NAME="${1:-}"
[[ "$ENV_NAME" == "dev" || "$ENV_NAME" == "prod" ]] || { echo "usage: $0 <dev|prod>"; exit 2; }
export AWS_REGION=ap-south-1 AWS_PAGER=""

PASSWORD="${WFA_DEMO_PASSWORD:-}"
if [[ -z "$PASSWORD" ]]; then
  read -rsp "Password for the demo users (12+ chars, upper, lower, number, symbol): " PASSWORD; echo
fi

POOL="$(aws cognito-idp list-user-pools --max-results 60 \
  --query "UserPools[?Name=='wfa-$ENV_NAME-users'].Id | [0]" --output text)"
[[ "$POOL" != "None" && -n "$POOL" ]] || { echo "User pool wfa-$ENV_NAME-users not found"; exit 1; }

ensure_user() {
  local email="$1" group="$2"
  if ! aws cognito-idp admin-get-user --user-pool-id "$POOL" --username "$email" >/dev/null 2>&1; then
    aws cognito-idp admin-create-user --user-pool-id "$POOL" --username "$email" \
      --message-action SUPPRESS \
      --user-attributes Name=email,Value="$email" Name=email_verified,Value=true >/dev/null
  fi
  aws cognito-idp admin-set-user-password --user-pool-id "$POOL" --username "$email" \
    --password "$PASSWORD" --permanent
  if [[ -n "$group" ]]; then
    aws cognito-idp admin-add-user-to-group --user-pool-id "$POOL" --username "$email" --group-name "$group"
  fi
  echo "ready: $email ${group:-(no group)}"
}

ensure_user hr.admin@example.com HR_Admin
ensure_user leadership@example.com Leadership
ensure_user nogroup@example.com ""
