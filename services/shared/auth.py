"""Application-level Cognito group authorisation for API Gateway events."""

from __future__ import annotations

import json
from typing import Any

ALLOWED_GROUPS = frozenset({"HR_Admin", "Leadership"})


class AuthorizationError(Exception):
    """Raised when the request has no usable identity or permitted group."""

    def __init__(self, status_code: int, code: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message


def _claims(event: dict[str, Any]) -> dict[str, Any] | None:
    request_context = event.get("requestContext") or {}
    authorizer = request_context.get("authorizer") or {}
    jwt = authorizer.get("jwt") or {}
    claims = jwt.get("claims")
    if isinstance(claims, dict) and claims:
        return claims
    # Permit direct Lambda/unit invocation with a Cognito authorizer context,
    # while never trusting query/body/header supplied identity claims.
    legacy = authorizer.get("claims")
    return legacy if isinstance(legacy, dict) and legacy else None


def _group_values(value: Any) -> set[str]:
    if isinstance(value, str):
        raw = value.strip()
        if raw.startswith("[") and raw.endswith("]"):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, list):
                return {str(part).strip() for part in parsed if str(part).strip()}
            # HTTP API JWT authorizers flatten array claims to "[a b]".
            raw = raw[1:-1]
        return {part.strip() for part in raw.replace(",", " ").split() if part.strip()}
    if isinstance(value, (list, tuple, set)):
        return {str(part).strip() for part in value if str(part).strip()}
    return set()


def require_group(event: dict[str, Any]) -> str:
    """Return an authorised Cognito group or raise 401/403.

    API Gateway's JWT authorizer validates signature, issuer, audience and
    expiry. This second check enforces the application's group boundary.
    """
    if not isinstance(event, dict):
        raise AuthorizationError(401, "unauthorized", "Authentication required")
    claims = _claims(event)
    if claims is None:
        raise AuthorizationError(401, "unauthorized", "Authentication required")
    groups = _group_values(claims.get("cognito:groups"))
    permitted = sorted(groups & ALLOWED_GROUPS)
    if not permitted:
        raise AuthorizationError(403, "forbidden", "Required group membership is missing")
    return permitted[0]
