"""Unit tests for shared API authentication and response helpers."""

from __future__ import annotations

import json
from decimal import Decimal

import pytest

from services.shared.auth import AuthorizationError, require_group
from services.shared.http import error, ok


def event(claims=None):
    return {"requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def test_permitted_groups_are_accepted():
    assert require_group(event({"cognito:groups": ["HR_Admin"]})) == "HR_Admin"
    assert require_group(event({"cognito:groups": "Leadership"})) == "Leadership"


def test_both_permitted_groups_resolve_deterministically():
    assert require_group(event({"cognito:groups": ["Leadership", "HR_Admin"]})) == "HR_Admin"


@pytest.mark.parametrize("payload", [{}, event({}), event(None)])
def test_missing_claims_are_401(payload):
    with pytest.raises(AuthorizationError) as result:
        require_group(payload)
    assert result.value.status_code == 401
    assert result.value.code == "unauthorized"


def test_wrong_group_is_403():
    with pytest.raises(AuthorizationError) as result:
        require_group(event({"cognito:groups": ["Employee"]}))
    assert result.value.status_code == 403
    assert result.value.code == "forbidden"


def test_http_shape_decimal_serialisation_and_no_wildcard_cors():
    success = ok({"integer": Decimal("2.0"), "decimal": Decimal("2.5")})
    assert success["statusCode"] == 200
    assert success["isBase64Encoded"] is False
    assert json.loads(success["body"]) == {"integer": 2, "decimal": 2.5}
    failure = error("forbidden", "No access", 403)
    assert json.loads(failure["body"]) == {"error": {"code": "forbidden", "message": "No access"}}
    assert failure["headers"].get("Access-Control-Allow-Origin") != "*"


def test_configured_cors_origin_is_explicit(monkeypatch):
    from services.shared.http import ok

    monkeypatch.setenv("CORS_ALLOW_ORIGIN", "https://dashboard.example.test")
    result = ok({"ready": True})
    assert result["headers"]["Access-Control-Allow-Origin"] == "https://dashboard.example.test"
    assert result["headers"]["Access-Control-Allow-Methods"] == "GET,OPTIONS"


def test_disallowed_configured_origin_is_not_emitted(monkeypatch):
    monkeypatch.setenv("CORS_ALLOW_ORIGIN", "https://dashboard.example.test")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://other.example.test")
    assert "Access-Control-Allow-Origin" not in ok({"ready": True})["headers"]
