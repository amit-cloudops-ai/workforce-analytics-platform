#!/usr/bin/env bash
# Bind Cognito callbacks + API CORS to the CloudFront origin, then publish the static frontend.
# Usage: bash scripts/bind_and_publish.sh dev   (needs an AWS admin session; region ap-south-1)
set -euo pipefail
TARGET="${1:-dev}"; ENV_DIR="infra/envs/$TARGET"; export AWS_REGION=ap-south-1
cd "$(dirname "$0")/.."
T="terraform -chdir=$ENV_DIR output -raw"
SITE="https://$($T cloudfront_domain)"
LOCAL=(); [[ "$TARGET" == dev ]] && LOCAL=("http://localhost:8080")
jlist() { python3 -c 'import json,sys; print(json.dumps(sys.argv[1:]))' "$@"; }
export TF_VAR_auth_callback_urls="$(jlist "$SITE/" "${LOCAL[@]}")"
export TF_VAR_auth_logout_urls="$TF_VAR_auth_callback_urls"
export TF_VAR_api_cors_origins="$(jlist "$SITE" "${LOCAL[@]}")"
terraform -chdir="$ENV_DIR" plan -input=false -no-color -out=site.tfplan | tee site-plan.txt | grep -E "^Plan:|No changes"
if grep -Eq 'Plan: [0-9]+ to add, [0-9]+ to change, [1-9][0-9]* to destroy' site-plan.txt; then
  echo "Refusing a plan that destroys resources." >&2; exit 1
fi
terraform -chdir="$ENV_DIR" apply -input=false -no-color site.tfplan | tail -1
rm -f site-plan.txt "$ENV_DIR/site.tfplan"
cat > frontend/config.json <<JSON
{
  "apiBaseUrl": "$($T api_url)",
  "cognitoDomain": "$($T cognito_domain)",
  "clientId": "$($T cognito_client_id)",
  "userPoolId": "$($T cognito_user_pool_id)",
  "region": "$AWS_REGION",
  "redirectUri": "$SITE/",
  "logoutUri": "$SITE/"
}
JSON
aws s3 sync frontend/ "s3://$($T frontend_bucket)/" --delete --exclude "mock/*" --exclude "README.md" --only-show-errors
aws cloudfront create-invalidation --distribution-id "$($T cloudfront_distribution_id)" --paths "/*" --query Invalidation.Id --output text
echo "published $SITE"
