"""Route coverage, OpenAPI response-shape and auth integration checks (moto)."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any
from unittest.mock import patch
from zipfile import ZipFile

import boto3
import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from services.api_attrition.handler import _response as attrition_response  # noqa: E402
from services.api_attrition.handler import lambda_handler as attrition_handler  # noqa: E402
from services.api_metrics.handler import lambda_handler as metrics_handler  # noqa: E402
from services.api_org.handler import lambda_handler as org_handler  # noqa: E402
from services.shared.http import error  # noqa: E402

SPEC = yaml.safe_load((ROOT / "docs" / "openapi.yaml").read_text(encoding="utf-8"))
ROUTES = {
    "/metrics/headcount": "HeadcountResponse",
    "/metrics/leave": "LeaveResponse",
    "/metrics/funnel": "FunnelResponse",
    "/attrition/top10": "AttritionResponse",
    "/org/tree": "OrgTreeResponse",
    "/system/health": "HealthResponse",
}
NOW = datetime(2026, 11, 27, 20, 0, tzinfo=UTC)
AUTHORIZED = {
    "requestContext": {
        "authorizer": {"jwt": {"claims": {"cognito:groups": ["HR_Admin"]}}}
    }
}


def create_table(db: Any, name: str, pk: str, sk: str | None = None):
    keys = [{"AttributeName": pk, "KeyType": "HASH"}]
    attrs = [{"AttributeName": pk, "AttributeType": "S"}]
    if sk:
        keys.append({"AttributeName": sk, "KeyType": "RANGE"})
        attrs.append({"AttributeName": sk, "AttributeType": "S"})
    table = db.create_table(
        TableName=name,
        KeySchema=keys,
        AttributeDefinitions=attrs,
        ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
    )
    table.wait_until_exists()
    return table


@pytest.fixture
def fixture_tables(monkeypatch):
    with mock_aws():
        db = boto3.resource("dynamodb", region_name="ap-south-1")
        analytics = create_table(db, "wfa-dev-analytics", "metric_name", "date")
        risk = create_table(db, "wfa-dev-attrition_risk", "period", "employee_id")
        employees = create_table(db, "wfa-dev-employees", "employee_id")
        monkeypatch.setenv("ANALYTICS_TABLE", "wfa-dev-analytics")
        monkeypatch.setenv("ATTRITION_RISK_TABLE", "wfa-dev-attrition_risk")
        monkeypatch.setenv("EMPLOYEES_TABLE", "wfa-dev-employees")

        metrics = {
            "headcount_engineering": {"2026-10": 2, "2026-11": 3},
            "hires_engineering": {"2026-10": 1, "2026-11": 1},
            "departures_engineering": {"2026-10": 0, "2026-11": 0},
            "headcount_total": {"2026-10": 2, "2026-11": 3},
            "hires_total": {"2026-10": 1, "2026-11": 1},
            "departures_total": {"2026-10": 0, "2026-11": 0},
            "leave_util_engineering": {"2026-11": 25.0},
            "leave_util_3mo_avg_engineering": {"2026-11": 20.0},
            "funnel_received": {"2026-11": 10},
            "funnel_shortlisted": {"2026-11": 8},
            "funnel_interviewed": {"2026-11": 5},
            "funnel_offered": {"2026-11": 3},
            "funnel_joined": {"2026-11": 2},
            "risk_band_low": {"2026-11": 0},
            "risk_band_medium": {"2026-11": 0},
            "risk_band_high": {"2026-11": 1},
        }
        for metric, values in metrics.items():
            for month, value in values.items():
                analytics.put_item(
                    Item={
                        "metric_name": metric,
                        "date": month,
                        "value": Decimal(str(value)),
                        "updated_at": "2026-11-27T00:00:00Z",
                    }
                )
        for metric, value, timestamp in (
            ("sys_api_requests", 5, "2026-11-27T19:00Z"),
            ("sys_api_requests", 7, "2026-11-27T19:15Z"),
            ("sys_api_requests", 12, "2026-11-27T19:30Z"),
            ("sys_api_requests", 3, "2026-11-27T19:45Z"),
            ("sys_api_5xx", 1, "2026-11-27T19:30Z"),
            ("sys_lambda_errors", 0, "2026-11-27T19:30Z"),
        ):
            analytics.put_item(
                Item={
                    "metric_name": metric,
                    "date": timestamp,
                    "value": Decimal(str(value)),
                    "updated_at": timestamp.replace("Z", ":00Z"),
                }
            )
        analytics.put_item(
            Item={
                "metric_name": "sys_api_requests",
                "date": "2026-11-27T17:30Z",
                "value": Decimal("500"),
                "updated_at": "2026-11-27T17:30:00Z",
            }
        )
        analytics.put_item(
            Item={
                "metric_name": "sys_aggregator_last_success",
                "date": "2026-11-27T19:00Z",
                "value": Decimal("1795806000"),
                "updated_at": "2026-11-27T19:00:00Z",
            }
        )
        risk.put_item(
            Item={
                "period": "2026-11",
                "employee_id": "E0001",
                "name": "Avery Test",
                "department": "engineering",
                "title": "Engineer",
                "risk_score": Decimal("71.5"),
                "band": "high",
                "performance_points": Decimal("30"),
                "leave_points": Decimal("25"),
                "tenure_points": Decimal("16.5"),
                "performance_score": 2,
                "leave_days_12m": 15,
                "tenure_months": 8,
            }
        )
        employees.put_item(
            Item={
                "employee_id": "E0001",
                "name": "Root",
                "title": "CEO",
                "department": "engineering",
                "status": "ACTIVE",
            }
        )
        yield db


def body(result: dict[str, Any]) -> dict[str, Any]:
    assert result["statusCode"] == 200
    return json.loads(result["body"])


def event_for(path: str, **query: str) -> dict[str, Any]:
    return {
        **AUTHORIZED,
        "rawPath": path,
        "queryStringParameters": query or None,
    }


def invoke(path: str, db: Any, *, now: datetime | None = None, **query: str) -> dict[str, Any]:
    event = event_for(path, **query)
    fixed = now or NOW
    if path.startswith("/metrics/") or path == "/system/health":
        with patch("services.api_metrics.handler.boto3.resource", return_value=db):
            with patch("services.api_metrics.handler._utc_now", return_value=fixed):
                return metrics_handler(event, None)
    if path == "/attrition/top10":
        with patch("services.api_attrition.handler.boto3.resource", return_value=db):
            with patch("services.api_attrition.handler._now_utc", return_value=fixed):
                with patch("services.api_attrition.handler._response") as response:
                    response.side_effect = lambda: attrition_response(
                        dynamodb=db,
                        now=fixed,
                        period="2026-11",
                    )
                    return attrition_handler(event, None)
    with patch("services.api_org.handler.boto3.resource", return_value=db):
        return org_handler(event, None)


def test_openapi_route_addition_without_route_test_fails_closed():
    declared = {
        path for path, methods in SPEC["paths"].items() if "get" in methods
    }
    assert declared == set(ROUTES)


def test_package_script_builds_all_required_lambda_bundles():
    result = subprocess.run(
        ["bash", "scripts/package.sh"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "packaged 5 function(s)" in result.stdout

    for function_name in ("aggregator", "api_metrics", "api_attrition", "api_org", "health_snapshot"):
        archive_path = ROOT / "build" / f"{function_name}.zip"
        assert archive_path.is_file()
        with ZipFile(archive_path) as archive:
            files = set(archive.namelist())
        assert "handler.py" in files
        assert "shared/auth.py" in files
        assert "shared/http.py" in files


def test_required_phase4_implementation_surfaces_exist():
    required = [
        ROOT / "services/shared/auth.py",
        ROOT / "services/shared/http.py",
        ROOT / "services/api_metrics/handler.py",
        ROOT / "services/api_attrition/handler.py",
        ROOT / "services/api_org/handler.py",
        ROOT / "services/health_snapshot/handler.py",
        ROOT / "tests/unit/test_shared.py",
        ROOT / "tests/unit/test_org_tree.py",
        ROOT / "tests/contract/test_api_contract.py",
    ]
    assert all(path.is_file() and path.stat().st_size > 0 for path in required)


@pytest.mark.parametrize("path,schema_name", ROUTES.items())
def test_each_lambda_route_response_matches_openapi(path, schema_name, fixture_tables):
    payload = body(invoke(path, fixture_tables))
    response_schema = {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$ref": f"#/components/schemas/{schema_name}",
        "components": SPEC["components"],
    }
    Draft202012Validator(
        response_schema,
        format_checker=FormatChecker(),
    ).validate(payload)


@pytest.mark.parametrize("path", ROUTES)
@pytest.mark.parametrize(
    "claims,expected_status",
    [
        (None, 401),
        ({"cognito:groups": ["Staff"]}, 403),
        ({"cognito:groups": ["Leadership"]}, 200),
    ],
)
def test_each_lambda_enforces_group_auth(path, claims, expected_status, fixture_tables):
    event = {
        "rawPath": path,
        "queryStringParameters": None,
        "requestContext": {"authorizer": {"jwt": {"claims": claims}}}
        if claims is not None
        else {},
    }
    if path.startswith("/metrics/") or path == "/system/health":
        target, handler = "services.api_metrics.handler.boto3.resource", metrics_handler
    elif path == "/attrition/top10":
        target, handler = "services.api_attrition.handler.boto3.resource", attrition_handler
    else:
        target, handler = "services.api_org.handler.boto3.resource", org_handler
    with patch(target, return_value=fixture_tables):
        if handler is metrics_handler:
            with patch("services.api_metrics.handler._utc_now", return_value=NOW):
                result = handler(event, None)
        elif handler is attrition_handler:
            with patch("services.api_attrition.handler._now_utc", return_value=NOW):
                result = handler(event, None)
        else:
            result = handler(event, None)
    assert result["statusCode"] == expected_status


@pytest.mark.parametrize(
    "month,expected",
    [
        ("2026-01", 200),
        ("2026-12", 200),
        ("2026-00", 400),
        ("2026-13", 400),
        ("2026-1", 400),
        ("26-01", 400),
        ("0000-01", 400),
        ("2026-02-01", 400),
    ],
)
def test_month_validation_accepts_only_valid_calendar_months(month, expected, fixture_tables):
    result = invoke("/metrics/leave", fixture_tables, month=month)
    assert result["statusCode"] == expected


@pytest.mark.parametrize("months", ["1", "12", "0", "13", "1.5", "01", "abc"])
def test_month_count_validation(months, fixture_tables):
    result = invoke("/metrics/headcount", fixture_tables, months=months)
    assert result["statusCode"] == (200 if months in {"1", "12"} else 400)


def test_headcount_arrays_are_ascending_aligned_and_zero_filled(fixture_tables):
    payload = body(invoke("/metrics/headcount", fixture_tables, months="2"))
    assert payload["months"] == ["2026-10", "2026-11"]
    engineering = next(row for row in payload["departments"] if row["slug"] == "engineering")
    assert engineering["headcount"] == [2, 3]
    sales = next(row for row in payload["departments"] if row["slug"] == "sales")
    assert sales["headcount"] == [0, 0]


def test_system_health_limits_series_to_sixty_minutes_and_reports_ok(fixture_tables):
    payload = body(invoke("/system/health", fixture_tables))
    assert payload["window_minutes"] == 60
    assert payload["api_requests"] == {
        "points": [
            {"ts": "2026-11-27T19:00:00Z", "value": 5.0},
            {"ts": "2026-11-27T19:15:00Z", "value": 7.0},
            {"ts": "2026-11-27T19:30:00Z", "value": 12.0},
            {"ts": "2026-11-27T19:45:00Z", "value": 3.0},
        ],
        "total": 27.0,
    }
    assert payload["aggregator"] == {
        "status": "ok",
        "last_success_at": "2026-11-27T19:00:00Z",
    }


def test_system_health_reports_stale_and_unknown_aggregator_states(fixture_tables):
    analytics = fixture_tables.Table("wfa-dev-analytics")
    analytics.put_item(
        Item={
            "metric_name": "sys_aggregator_last_success",
            "date": "2026-11-27T19:00Z",
            "value": Decimal(str(int(NOW.timestamp()) - 27 * 3600)),
            "updated_at": "2026-11-27T19:00:00Z",
        }
    )
    stale = body(invoke("/system/health", fixture_tables))
    assert stale["aggregator"]["status"] == "stale"

    analytics.delete_item(
        Key={
            "metric_name": "sys_aggregator_last_success",
            "date": "2026-11-27T19:00Z",
        }
    )
    unknown = body(invoke("/system/health", fixture_tables))
    assert unknown["aggregator"] == {"status": "unknown"}


def test_attrition_top10_is_ranked_and_contains_all_three_factors(fixture_tables):
    payload = body(invoke("/attrition/top10", fixture_tables))
    assert len(payload["employees"]) == 1
    assert payload["employees"][0]["rank"] == 1
    assert {
        factor["factor"] for factor in payload["employees"][0]["factors"]
    } == {"performance", "leave", "tenure"}
    assert payload["distribution"] == {"low": 0, "medium": 0, "high": 1}


def test_attrition_missing_distribution_metric_returns_generic_500(fixture_tables):
    fixture_tables.Table("wfa-dev-analytics").delete_item(
        Key={"metric_name": "risk_band_high", "date": "2026-11"}
    )
    result = invoke("/attrition/top10", fixture_tables)
    assert result["statusCode"] == 500
    assert json.loads(result["body"]) == {
        "error": {
            "code": "internal_error",
            "message": "An unexpected error occurred",
        }
    }


def test_attrition_ties_sort_by_employee_id_and_distribution_uses_analytics(fixture_tables):
    table = fixture_tables.Table("wfa-dev-attrition_risk")
    for index in range(2, 13):
        employee_id = f"E{index:04d}"
        table.put_item(
            Item={
                "period": "2026-11",
                "employee_id": employee_id,
                "name": f"Test {index}",
                "department": "engineering",
                "title": "Engineer",
                "risk_score": Decimal("71.5"),
                "band": "high",
                "performance_points": Decimal("30"),
                "leave_points": Decimal("25"),
                "tenure_points": Decimal("16.5"),
                "performance_score": 2,
                "leave_days_12m": 15,
                "tenure_months": 8,
            }
        )
    payload = body(invoke("/attrition/top10", fixture_tables))
    ids = [row["employee_id"] for row in payload["employees"]]
    assert len(ids) == 10
    assert ids == sorted(ids)
    # Twelve risk rows exist, but the published distribution is read from
    # the aggregator-owned risk_band_* metrics, not recounted in this handler.
    assert payload["distribution"] == {"low": 0, "medium": 0, "high": 1}


def test_unexpected_database_error_returns_generic_500(monkeypatch):
    monkeypatch.setenv("ANALYTICS_TABLE", "wfa-dev-analytics")
    with patch(
        "services.api_metrics.handler.boto3.resource",
        side_effect=RuntimeError("simulated database failure"),
    ):
        result = metrics_handler(event_for("/metrics/leave", month="2026-11"), None)
    assert result["statusCode"] == 500
    assert json.loads(result["body"]) == {
        "error": {
            "code": "internal_error",
            "message": "An unexpected error occurred",
        }
    }


def test_error_envelope_matches_openapi():
    payload = json.loads(error("unauthorized", "Authentication required", 401)["body"])
    Draft202012Validator(
        SPEC["components"]["schemas"]["Error"],
        format_checker=FormatChecker(),
    ).validate(payload)
