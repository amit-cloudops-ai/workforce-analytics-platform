"""HTTP response, CORS and Decimal-safe JSON helpers shared by API Lambdas."""

from __future__ import annotations

import json
import os
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any


def _cors_headers() -> dict[str, str]:
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Cache-Control": "no-store",
        "Vary": "Origin",
    }
    configured_origin = os.environ.get("CORS_ALLOW_ORIGIN", "").strip().rstrip("/")
    allowed_origins = {
        value.strip().rstrip("/")
        for value in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
        if value.strip()
    }
    if configured_origin and (not allowed_origins or configured_origin in allowed_origins):
        headers.update({
            "Access-Control-Allow-Origin": configured_origin,
            "Access-Control-Allow-Headers": "Authorization,Content-Type",
            "Access-Control-Allow-Methods": "GET,OPTIONS",
            "Access-Control-Max-Age": "600",
        })
    return headers


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        if value == value.to_integral_value():
            return int(value)
        return float(value)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            raise TypeError("naive datetime is not JSON serialisable")
        return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    if isinstance(value, date):
        return value.isoformat()
    raise TypeError(f"Object of type {type(value).__name__} is not JSON serialisable")


def response(status_code: int, body: dict[str, Any]) -> dict[str, Any]:
    """Return the API Gateway Lambda proxy response with the agreed body shape."""
    return {
        "statusCode": status_code,
        "headers": _cors_headers(),
        "isBase64Encoded": False,
        "body": json.dumps(
            body,
            default=_json_default,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ),
    }


def ok(body: dict[str, Any]) -> dict[str, Any]:
    return response(200, body)


def error(code: str, message: str, status: int) -> dict[str, Any]:
    return response(status, {"error": {"code": code, "message": message}})
