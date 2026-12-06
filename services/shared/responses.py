"""API response helpers: exact OpenAPI shapes, CORS headers and Decimal-safe JSON (WFA-019)."""

from __future__ import annotations

import json
import os
from decimal import Decimal
from typing import Any

# Single allowed browser origin, e.g. "https://d111111abcdef8.cloudfront.net" (scheme + host, no path).
# Terraform's compute module sets it from the CloudFront domain. If it is missing, or "*", no
# Access-Control-Allow-Origin header is sent, so CORS fails closed instead of opening up the API.
ALLOWED_ORIGIN_ENV = "ALLOWED_ORIGIN"


def _json_default(value: Any) -> Any:
    """Serialise DynamoDB Decimals: whole numbers become int, everything else float."""
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("NaN and Infinity cannot be serialised to JSON")
        return int(value) if value == value.to_integral_value() else float(value)
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serialisable")


def dumps(body: Any) -> str:
    """Compact, strict JSON. Unsupported types raise instead of being silently stringified."""
    return json.dumps(body, default=_json_default, separators=(",", ":"), allow_nan=False)


def _headers() -> dict[str, str]:
    headers = {
        "Content-Type": "application/json",
        "Cache-Control": "no-store",
        "Access-Control-Allow-Headers": "Authorization,Content-Type",
        "Access-Control-Allow-Methods": "GET,OPTIONS",
        "Vary": "Origin",
    }
    origin = os.environ.get(ALLOWED_ORIGIN_ENV, "").strip().rstrip("/")
    if origin and origin != "*":
        headers["Access-Control-Allow-Origin"] = origin
    return headers


def ok(body: Any, status: int = 200) -> dict[str, Any]:
    """Successful API Gateway HTTP API (payload v2.0) response with a JSON body."""
    if not 200 <= status <= 299:
        raise ValueError("ok() needs a 2xx status; use error() for failures")
    return {"statusCode": status, "headers": _headers(), "body": dumps(body)}


def error(code: str, message: str, status: int) -> dict[str, Any]:
    """Error response in the OpenAPI ``Error`` shape: {"error": {"code": ..., "message": ...}}."""
    if not isinstance(code, str) or not code:
        raise ValueError("error code must be a non-empty string")
    if not isinstance(message, str):
        raise ValueError("error message must be a string")
    if not 400 <= status <= 599:
        raise ValueError("error() needs a 4xx or 5xx status")
    return {
        "statusCode": status,
        "headers": _headers(),
        "body": dumps({"error": {"code": code, "message": message}}),
    }
