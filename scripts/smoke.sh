#!/usr/bin/env bash
# End-to-end check of a deployed environment. Exits non-zero on the first failure.
# Usage: scripts/smoke.sh <dev|prod>
# On dev it signs in the demo users (see create_users.sh). Prod does not allow
# password sign-in from the API, so only the unauthenticated checks run there.
set -euo pipefail
ENV_NAME="${1:-}"
[[ "$ENV_NAME" == "dev" || "$ENV_NAME" == "prod" ]] || { echo "usage: $0 <dev|prod>"; exit 2; }
export AWS_REGION=ap-south-1 AWS_PAGER=""
ROUTES=(/metrics/headcount /metrics/leave /metrics/funnel /system/health /attrition/top10 /org/tree)

pass() { echo "ok   $*"; }
fail() { echo "FAIL $*" >&2; exit 1; }
found() { [[ -n "$1" && "$1" != "None" ]] || fail "$2 not found"; }
status() { curl -s -o /dev/null -w '%{http_code}' --max-time 30 "$@"; }

DOMAIN="$(aws cloudfront list-distributions \
  --query "DistributionList.Items[?Comment=='Workforce Analytics $ENV_NAME SPA'].DomainName | [0]" --output text)"
found "$DOMAIN" "CloudFront distribution"
API="$(aws apigatewayv2 get-apis --query "Items[?Name=='wfa-$ENV_NAME-api'].ApiEndpoint | [0]" --output text)"
found "$API" "HTTP API"
SITE="https://$DOMAIN"

[[ "$(status "$SITE/")" == 200 ]] || fail "site did not return 200"
curl -sI --max-time 30 "$SITE/" | grep -qi '^content-security-policy:' || fail "CSP header missing"
CONFIG="$(curl -sf --max-time 30 "$SITE/config.json")" || fail "config.json missing"
grep -q "$API" <<<"$CONFIG" || fail "config.json does not point at $API"
pass "site $SITE"

for route in "${ROUTES[@]}"; do
  code="$(status "$API$route")"
  [[ "$code" == 401 ]] || fail "$route without a token returned $code, expected 401"
done
pass "all 6 routes reject anonymous requests"

ALLOW="$(curl -sI --max-time 30 -X OPTIONS "$API/org/tree" -H "Origin: $SITE" \
  -H 'Access-Control-Request-Method: GET' -H 'Access-Control-Request-Headers: authorization' \
  | tr -d '\r' | awk -F': ' 'tolower($1)=="access-control-allow-origin"{print $2}')"
[[ "$ALLOW" == "$SITE" ]] || fail "CORS does not allow $SITE"
pass "CORS allows the site"

if [[ "$ENV_NAME" == "prod" ]]; then
  echo "prod: sign in through the browser to complete the authenticated checks"
  exit 0
fi

PASSWORD="${WFA_DEMO_PASSWORD:-}"
if [[ -z "$PASSWORD" ]]; then read -rsp "Demo user password: " PASSWORD; echo; fi
POOL="$(aws cognito-idp list-user-pools --max-results 60 \
  --query "UserPools[?Name=='wfa-$ENV_NAME-users'].Id | [0]" --output text)"
found "$POOL" "user pool"
CLIENT="$(aws cognito-idp list-user-pool-clients --user-pool-id "$POOL" \
  --query "UserPoolClients[?ClientName=='wfa-$ENV_NAME-spa'].ClientId | [0]" --output text)"
found "$CLIENT" "app client"

token() {
  # AWS CLI v2 cannot read request JSON from a pipe, so use a private temp file
  # (mktemp creates it 0600). The password never appears in the process list.
  local request rc=0
  request="$(mktemp)" || return 1
  WFA_PW="$PASSWORD" python3 -c 'import json,os,sys
print(json.dumps({"UserPoolId":sys.argv[1],"ClientId":sys.argv[2],"AuthFlow":"ADMIN_USER_PASSWORD_AUTH",
"AuthParameters":{"USERNAME":sys.argv[3],"PASSWORD":os.environ["WFA_PW"]}}))' "$POOL" "$CLIENT" "$1" > "$request" \
    && aws cognito-idp admin-initiate-auth --cli-input-json "file://$request" \
      --query AuthenticationResult.IdToken --output text || rc=$?
  rm -f "$request"
  return "$rc"
}
call() { printf 'header = "Authorization: Bearer %s"\n' "$1" | status -K - "$API$2"; }

HR="$(token hr.admin@example.com)" || fail "HR admin sign-in"
LEAD="$(token leadership@example.com)" || fail "leadership sign-in"
NOBODY="$(token nogroup@example.com)" || fail "no-group sign-in"

for route in "${ROUTES[@]}"; do
  for pair in "HR_Admin:$HR:200" "Leadership:$LEAD:200" "no-group:$NOBODY:403"; do
    IFS=: read -r who jwt want <<<"$pair"
    code="$(call "$jwt" "$route")"
    [[ "$code" == "$want" ]] || fail "$route as $who returned $code, expected $want"
  done
  pass "$route: 200 for both groups, 403 without a group"
done
echo "SMOKE: PASS"
