#!/usr/bin/env bash
# Lambda packaging contract (see docs/02-architecture.md):
#   services/<function>/handler.py  +  services/shared/  (+ optional services/<function>/requirements.txt)
#   -> build/<function>.zip   (handler.lambda_handler at the zip root)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
rm -rf build && mkdir -p build

count=0
for dir in services/*/; do
  name="$(basename "$dir")"
  [[ "$name" == "shared" ]] && continue
  [[ -f "$dir/handler.py" ]] || continue
  tmp="$(mktemp -d)"
  cp -r "$dir"/. "$tmp"/
  cp -r services/shared "$tmp"/shared
  if [[ -f "$dir/requirements.txt" ]]; then
    # Lambda runs arm64/python3.12: fetch matching wheels regardless of build host.
    pip install -q -r "$dir/requirements.txt" -t "$tmp" --platform manylinux2014_aarch64 --python-version 3.12 --implementation cp --only-binary=:all:
  fi
  # Fixed order, timestamps and permissions: identical source gives an identical zip.
  find "$tmp" -type d -name __pycache__ -prune -exec rm -rf {} +
  find "$tmp" -type d -exec chmod 755 {} +
  find "$tmp" -type f -exec chmod 644 {} +
  find "$tmp" -exec env TZ=UTC touch -t 198001010000 {} +
  (cd "$tmp" && find . -type f ! -name '*.pyc' ! -path './tests/*' | LC_ALL=C sort | TZ=UTC zip -X -q "$ROOT/build/$name.zip" -@)
  rm -rf "$tmp"
  echo "built build/$name.zip"
  count=$((count + 1))
done
echo "packaged $count function(s)"
