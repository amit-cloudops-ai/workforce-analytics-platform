#!/usr/bin/env bash
# Lambda packaging contract (see docs/02-architecture.md):
# services/<function>/handler.py + services/shared/ (+ optional requirements.txt)
# -> build/<function>.zip (handler.lambda_handler at the zip root)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
rm -rf build && mkdir -p build

required_functions=(aggregator api_metrics api_attrition api_org)
for name in "${required_functions[@]}"; do
  if [[ ! -f "services/$name/handler.py" ]]; then
    echo "ERROR: required Lambda handler is missing: services/$name/handler.py" >&2
    exit 1
  fi
done

count=0
for dir in services/*/; do
  name="$(basename "$dir")"
  [[ "$name" == "shared" ]] && continue
  [[ -f "$dir/handler.py" ]] || continue
  tmp="$(mktemp -d)"
  cp -r "$dir"/. "$tmp"/
  cp -r services/shared "$tmp"/shared
  if [[ -f "$dir/requirements.txt" ]]; then
    pip install -q -r "$dir/requirements.txt" -t "$tmp"
  fi
  (cd "$tmp" && zip -qr "$ROOT/build/$name.zip" . -x '*/__pycache__/*' -x '*.pyc' -x 'tests/*')
  rm -rf "$tmp"

  for required_file in handler.py shared/auth.py shared/http.py; do
    if ! unzip -Z1 "$ROOT/build/$name.zip" | grep -Fxq "$required_file"; then
      echo "ERROR: $name package is missing $required_file" >&2
      exit 1
    fi
  done
  echo "built build/$name.zip"
  count=$((count + 1))
done

if [[ "$count" -ne "${#required_functions[@]}" ]]; then
  echo "ERROR: expected ${#required_functions[@]} Lambda packages, built $count" >&2
  exit 1
fi
echo "packaged $count required Lambda functions"
