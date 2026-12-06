"""Unit tests for the shared Lambda library: auth, responses, errors, CORS, Decimal-safe JSON (WFA-019)."""

from __future__ import annotations

import ast
import json
import logging
import shutil
import subprocess
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
import yaml
from jsonschema import Draft7Validator

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from services.shared import ALLOWED_GROUPS, dumps, error, ok, parse_groups, require_group  # noqa: E402

SHARED_DIR = ROOT / "services" / "shared"
OPENAPI_PATH = ROOT / "docs" / "openapi.yaml"
ORIGIN = "https://d111111abcdef8.cloudfront.net"


@pytest.fixture(autouse=True)
def _allowed_origin(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALLOWED_ORIGIN", ORIGIN)


def _event(**claims: Any) -> dict[str, Any]:
    return {"requestContext": {"authorizer": {"jwt": {"claims": claims}}}}


def _body(response: dict[str, Any]) -> Any:
    return json.loads(response["body"])


@pytest.fixture(scope="module")
def spec() -> dict[str, Any]:
    with OPENAPI_PATH.open(encoding="utf-8") as source:
        return yaml.safe_load(source)


# ---------------------------------------------------------------- require_group: allowed


@pytest.mark.parametrize(
    "groups",
    [
        "[HR_Admin]",
        "[Leadership]",
        "[HR_Admin Leadership]",
        "[Leadership HR_Admin]",
        "[Employees Leadership]",  # extra groups do not matter
        "HR_Admin",
        "HR_Admin,Other",
        '["Leadership"]',
        '["Other", "HR_Admin"]',
        ["HR_Admin"],
        ["Employees", "Leadership"],
    ],
)
def test_allowed_groups_pass(groups: Any) -> None:
    assert require_group(_event(**{"cognito:groups": groups, "sub": "u-1"})) is None


def test_allowed_groups_are_exactly_the_two_from_the_contract() -> None:
    assert ALLOWED_GROUPS == {"HR_Admin", "Leadership"}


# ---------------------------------------------------------------- require_group: 403


@pytest.mark.parametrize(
    "groups",
    [
        "[Employees]",
        "[]",
        "",
        "   ",
        "[HR_Administrator]",  # near miss must not match
        "[NotLeadership]",
        "[hr_admin]",  # case-sensitive
        "[HR Admin]",  # two tokens, neither is a group
        ["Employees"],
        [],
        None,
        123,
        {"HR_Admin": True},
    ],
)
def test_users_without_an_allowed_group_get_403(groups: Any) -> None:
    response = require_group(_event(**{"cognito:groups": groups, "sub": "u-1"}))

    assert response is not None
    assert response["statusCode"] == 403
    assert _body(response)["error"]["code"] == "forbidden"


def test_claims_without_a_groups_claim_get_403() -> None:
    response = require_group(_event(sub="u-1", email="someone@example.com"))

    assert response is not None
    assert response["statusCode"] == 403


# ---------------------------------------------------------------- require_group: 401


@pytest.mark.parametrize(
    "event",
    [
        None,
        "not an event",
        [],
        {},
        {"requestContext": {}},
        {"requestContext": {"authorizer": {}}},
        {"requestContext": {"authorizer": {"jwt": {}}}},
        {"requestContext": {"authorizer": {"jwt": {"claims": {}}}}},
        {"requestContext": {"authorizer": {"jwt": {"claims": None}}}},
        {"requestContext": {"authorizer": {"jwt": {"claims": "x"}}}},
        {"requestContext": {"authorizer": None}},
        {"requestContext": None},
    ],
)
def test_missing_claims_get_401(event: Any) -> None:
    response = require_group(event)

    assert response is not None
    assert response["statusCode"] == 401
    assert _body(response)["error"]["code"] == "unauthorized"


def test_groups_in_the_wrong_place_do_not_authorise() -> None:
    event = {"cognito:groups": "[HR_Admin]", "headers": {"cognito:groups": "[HR_Admin]"}}

    response = require_group(event)

    assert response is not None
    assert response["statusCode"] == 401


def test_claims_and_groups_are_never_logged(caplog: pytest.LogCaptureFixture) -> None:
    with caplog.at_level(logging.DEBUG):
        require_group(_event(**{"cognito:groups": "[Employees]", "email": "someone@example.com"}))
        require_group({})

    assert "someone@example.com" not in caplog.text
    assert "Employees" not in caplog.text
    assert "rejected" in caplog.text  # but the denial itself is visible to operators


def test_parse_groups_handles_every_known_shape() -> None:
    assert parse_groups("[a b c]") == {"a", "b", "c"}
    assert parse_groups("[a,b]") == {"a", "b"}
    assert parse_groups('["a","b"]') == {"a", "b"}
    assert parse_groups("a") == {"a"}
    assert parse_groups(["a", " b "]) == {"a", "b"}
    assert parse_groups("['a']") == {"a"}
    assert parse_groups(None) == set()
    assert parse_groups(5) == set()


# ---------------------------------------------------------------- ok()


def test_ok_returns_an_http_api_v2_response_with_json_body() -> None:
    response = ok({"hello": "world", "n": 3})

    assert response["statusCode"] == 200
    assert response["headers"]["Content-Type"] == "application/json"
    assert isinstance(response["body"], str)
    assert _body(response) == {"hello": "world", "n": 3}
    assert " " not in response["body"]  # compact


def test_ok_accepts_other_2xx_statuses_but_not_errors() -> None:
    assert ok({}, 201)["statusCode"] == 201
    for bad in (199, 301, 404, 500):
        with pytest.raises(ValueError):
            ok({}, bad)


def test_ok_handles_empty_and_non_object_bodies() -> None:
    assert _body(ok({})) == {}
    assert _body(ok([])) == []
    assert _body(ok({"months": [], "total": 0})) == {"months": [], "total": 0}


# ---------------------------------------------------------------- Decimal-safe JSON


def test_decimals_become_int_when_whole_and_float_otherwise() -> None:
    assert dumps({"a": Decimal("26"), "b": Decimal("57.1"), "c": Decimal("-0.5"), "d": Decimal("2.0")}) == (
        '{"a":26,"b":57.1,"c":-0.5,"d":2}'
    )


def test_nested_decimals_from_dynamodb_round_trip() -> None:
    from_dynamodb = {
        "months": ["2026-10", "2026-11"],
        "departments": [
            {"slug": "sales", "headcount": [Decimal("13"), Decimal("14")], "pct": Decimal("64.1")},
        ],
        "total": Decimal("27"),
    }

    parsed = _body(ok(from_dynamodb))

    assert parsed == {
        "months": ["2026-10", "2026-11"],
        "departments": [{"slug": "sales", "headcount": [13, 14], "pct": 64.1}],
        "total": 27,
    }
    assert isinstance(parsed["total"], int)
    assert isinstance(parsed["departments"][0]["headcount"][0], int)
    assert isinstance(parsed["departments"][0]["pct"], float)


@pytest.mark.parametrize("bad", [Decimal("NaN"), Decimal("Infinity"), float("nan"), float("inf")])
def test_non_finite_numbers_are_rejected(bad: Any) -> None:
    with pytest.raises(ValueError):
        dumps({"x": bad})


@pytest.mark.parametrize("bad", [{1, 2}, object(), b"bytes"])
def test_unsupported_types_raise_instead_of_being_stringified(bad: Any) -> None:
    with pytest.raises(TypeError):
        dumps({"x": bad})


# ---------------------------------------------------------------- error()


def test_error_has_the_exact_openapi_shape(spec: dict[str, Any]) -> None:
    response = error("bad_request", "months must be between 1 and 12", 400)

    assert response["statusCode"] == 400
    assert _body(response) == {"error": {"code": "bad_request", "message": "months must be between 1 and 12"}}
    Draft7Validator(spec["components"]["schemas"]["Error"]).validate(_body(response))


def test_401_403_and_500_bodies_validate_against_the_openapi_error_schema(spec: dict[str, Any]) -> None:
    schema = spec["components"]["schemas"]["Error"]
    for name in ("Unauthorized", "Forbidden", "ServerError"):  # the responses the contract declares
        ref = spec["components"]["responses"][name]["content"]["application/json"]["schema"]["$ref"]
        assert ref == "#/components/schemas/Error"

    responses = [
        require_group({}),
        require_group(_event(**{"cognito:groups": "[Employees]"})),
        error("internal_error", "Unexpected error", 500),
    ]
    assert [r["statusCode"] for r in responses if r] == [401, 403, 500]
    for response in responses:
        assert response is not None
        Draft7Validator(schema).validate(_body(response))


@pytest.mark.parametrize(
    ("code", "message", "status"),
    [("", "m", 400), (None, "m", 400), ("c", None, 400), ("c", "m", 200), ("c", "m", 399), ("c", "m", 600)],
)
def test_error_rejects_misuse(code: Any, message: Any, status: int) -> None:
    with pytest.raises(ValueError):
        error(code, message, status)


# ---------------------------------------------------------------- CORS


def test_cors_headers_are_on_success_and_error_responses() -> None:
    for response in (ok({}), error("bad_request", "x", 400), require_group({})):
        assert response is not None
        headers = response["headers"]
        assert headers["Access-Control-Allow-Origin"] == ORIGIN
        assert "Authorization" in headers["Access-Control-Allow-Headers"]
        assert headers["Access-Control-Allow-Methods"] == "GET,OPTIONS"
        assert headers["Vary"] == "Origin"
        assert headers["Cache-Control"] == "no-store"


def test_cors_origin_tolerates_whitespace_and_trailing_slash(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ALLOWED_ORIGIN", f"  {ORIGIN}/ ")

    assert ok({})["headers"]["Access-Control-Allow-Origin"] == ORIGIN


@pytest.mark.parametrize("value", [None, "", "   ", "*"])
def test_cors_fails_closed_when_origin_is_missing_or_wildcard(
    monkeypatch: pytest.MonkeyPatch, value: str | None
) -> None:
    if value is None:
        monkeypatch.delenv("ALLOWED_ORIGIN")
    else:
        monkeypatch.setenv("ALLOWED_ORIGIN", value)

    response = ok({})

    assert "Access-Control-Allow-Origin" not in response["headers"]
    assert response["statusCode"] == 200  # the API still works; browsers simply refuse cross-origin use


def test_each_response_gets_its_own_headers_dict() -> None:
    first, second = ok({}), ok({})
    first["headers"]["X-Test"] = "1"

    assert "X-Test" not in second["headers"]


# ---------------------------------------------------------------- packaging contract


def test_library_works_in_the_lambda_zip_layout_as_top_level_shared(tmp_path: Path) -> None:
    """scripts/package.sh copies services/shared to <zip root>/shared; imports must still resolve."""
    shutil.copytree(SHARED_DIR, tmp_path / "shared", ignore=shutil.ignore_patterns("__pycache__"))
    code = (
        "import json, sys\n"
        f"sys.path.insert(0, {str(tmp_path)!r})\n"
        "import shared\n"
        "from shared import ok, error, require_group\n"
        f"assert shared.__file__.startswith({str(tmp_path)!r}), shared.__file__\n"
        "codes = [ok({'a': 1})['statusCode'], error('x', 'y', 400)['statusCode']]\n"
        "codes.append(require_group({})['statusCode'])\n"
        "print(json.dumps(codes))\n"
    )

    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=False)

    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout) == [200, 400, 401]


def test_shared_library_uses_only_the_standard_library_and_relative_imports() -> None:
    for path in SHARED_DIR.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [alias.name.split(".")[0] for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names = [(node.module or "").split(".")[0]]
            else:
                continue
            for name in names:
                assert name in sys.stdlib_module_names or name == "__future__", f"{path.name} imports {name}"
