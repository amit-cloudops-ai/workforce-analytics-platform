"""Shared API auth and response tests."""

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


@pytest.mark.parametrize("payload", [{}, event({}), event(None)])
def test_missing_claims_are_401(payload):
    with pytest.raises(AuthorizationError) as result:
        require_group(payload)
    assert result.value.status_code == 401


@pytest.mark.parametrize(
    "group_claim,expected",
    [
        ('["HR_Admin"]', "HR_Admin"),
        ('["Leadership","HR_Admin"]', "HR_Admin"),
        ("HR_Admin,Leadership", "HR_Admin"),
        ("[HR_Admin]", "HR_Admin"),
        ("[Leadership]", "Leadership"),
        ("[Leadership HR_Admin]", "HR_Admin"),
    ],
)
def test_string_encoded_group_claims_are_parsed(group_claim, expected):
    assert require_group(event({"cognito:groups": group_claim})) == expected


def test_wrong_group_is_403():
    with pytest.raises(AuthorizationError) as result:
        require_group(event({"cognito:groups": ["Employee"]}))
    assert result.value.status_code == 403


def test_response_shape_decimal_serialisation_and_explicit_cors(monkeypatch):
    monkeypatch.setenv("CORS_ALLOW_ORIGIN", "https://app.example")
    monkeypatch.setenv(
        "CORS_ALLOWED_ORIGINS",
        "https://app.example,http://localhost:4321",
    )
    success = ok({"integer": Decimal("2.0"), "decimal": Decimal("2.5")})
    assert set(success) == {"statusCode", "headers", "isBase64Encoded", "body"}
    assert success["statusCode"] == 200
    assert success["isBase64Encoded"] is False
    assert success["headers"]["Access-Control-Allow-Origin"] == "https://app.example"
    assert success["headers"]["Access-Control-Allow-Headers"] == "Authorization,Content-Type"
    assert success["headers"]["Access-Control-Allow-Methods"] == "GET,OPTIONS"
    assert success["headers"]["Access-Control-Max-Age"] == "600"
    assert success["headers"]["Cache-Control"] == "no-store"
    assert success["headers"]["Vary"] == "Origin"
    assert json.loads(success["body"]) == {"integer": 2, "decimal": 2.5}
    failure = error("forbidden", "No access", 403)
    assert json.loads(failure["body"]) == {"error": {"code": "forbidden", "message": "No access"}}
    assert failure["headers"]["Access-Control-Allow-Origin"] == "https://app.example"


def test_cors_does_not_emit_unapproved_origin(monkeypatch):
    monkeypatch.setenv("CORS_ALLOW_ORIGIN", "https://evil.example")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://app.example")
    result = ok({"ok": True})
    assert "Access-Control-Allow-Origin" not in result["headers"]
