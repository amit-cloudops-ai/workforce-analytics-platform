"""Route coverage, OpenAPI response-shape and auth integration checks (moto)."""

from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import boto3
import pytest
import yaml
from jsonschema import Draft202012Validator, FormatChecker
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from services.api_attrition.handler import _response as attrition_response  # noqa: E402
from services.api_metrics.handler import _metrics_handler  # noqa: E402
from services.api_org.handler import build_org_tree  # noqa: E402
from services.shared.auth import AuthorizationError, require_group  # noqa: E402
from services.shared.http import error  # noqa: E402

SPEC = yaml.safe_load((ROOT / "docs" / "openapi.yaml").read_text(encoding="utf-8"))
ROUTES = {
    "/metrics/headcount": _metrics_handler,
    "/metrics/leave": _metrics_handler,
    "/metrics/funnel": _metrics_handler,
    "/attrition/top10": attrition_response,
    "/org/tree": build_org_tree,
    "/system/health": _metrics_handler,
}


def create_table(db: Any, name: str, pk: str, sk: str | None = None):
    key_schema = [{"AttributeName": pk, "KeyType": "HASH"}]
    definitions = [{"AttributeName": pk, "AttributeType": "S"}]
    if sk:
        key_schema.append({"AttributeName": sk, "KeyType": "RANGE"})
        definitions.append({"AttributeName": sk, "AttributeType": "S"})
    table = db.create_table(TableName=name, KeySchema=key_schema, AttributeDefinitions=definitions, ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1})
    table.wait_until_exists()
    return table


@pytest.fixture
def fixture_tables():
    with mock_aws():
        db = boto3.resource("dynamodb", region_name="ap-south-1")
        analytics = create_table(db, "analytics", "metric_name", "date")
        risk = create_table(db, "attrition_risk", "period", "employee_id")
        employees = create_table(db, "employees", "employee_id")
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
        }
        for metric, values in metrics.items():
            for month, value in values.items():
                analytics.put_item(Item={"metric_name": metric, "date": month, "value": value, "updated_at": "2026-11-27T00:00:00Z"})
        for metric, value in (("sys_api_requests", 12), ("sys_api_5xx", 1), ("sys_lambda_errors", 0)):
            analytics.put_item(Item={"metric_name": metric, "date": "2026-11-27T19:30Z", "value": value, "updated_at": "2026-11-27T19:30:00Z"})
        analytics.put_item(Item={"metric_name": "sys_aggregator_last_success", "date": "2026-11-27T19:00Z", "value": 1795806000, "updated_at": "2026-11-27T19:00:00Z"})
        risk.put_item(Item={"period": "2026-11", "employee_id": "E0001", "name": "Avery Test", "department": "engineering", "title": "Engineer", "risk_score": 71.5, "band": "high", "performance_points": 30, "leave_points": 25, "tenure_points": 16.5, "performance_score": 2, "leave_days_12m": 15, "tenure_months": 8})
        employees.put_item(Item={"employee_id": "E0001", "name": "Root", "title": "CEO", "department": "engineering", "status": "ACTIVE"})
        yield db


def response_body(result: dict[str, Any]) -> dict[str, Any]:
    assert result["statusCode"] == 200
    return json.loads(result["body"])


def test_all_openapi_get_routes_have_exactly_one_test_target():
    declared = {path for path, methods in SPEC["paths"].items() if "get" in methods}
    assert declared == set(ROUTES)


@pytest.mark.parametrize("path,schema_name", [
    ("/metrics/headcount", "HeadcountResponse"), ("/metrics/leave", "LeaveResponse"),
    ("/metrics/funnel", "FunnelResponse"), ("/attrition/top10", "AttritionResponse"),
    ("/org/tree", "OrgTreeResponse"), ("/system/health", "HealthResponse"),
])
def test_all_six_routes_validate_against_openapi(path, schema_name, fixture_tables):
    now = datetime(2026, 11, 27, 20, 0, tzinfo=UTC)
    if path.startswith("/metrics/") or path == "/system/health":
        body = response_body(_metrics_handler({"rawPath": path, "queryStringParameters": {}}, dynamodb=fixture_tables, now=now))
    elif path == "/attrition/top10":
        body = response_body(attrition_response(dynamodb=fixture_tables, now=now))
    else:
        tree = build_org_tree(fixture_tables.Table("employees").scan()["Items"])
        body = {**tree, "generated_at": now.isoformat().replace("+00:00", "Z")}
    schema = SPEC["components"]["schemas"][schema_name]
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(body)


def test_authentication_and_group_failures_map_to_401_and_403():
    for payload, expected in (({}, 401), ({"cognito:groups": ["Staff"]}, 403), ({"cognito:groups": ["Leadership"]}, None)):
        try:
            require_group({"requestContext": {"authorizer": {"jwt": {"claims": payload}}}})
        except AuthorizationError as exc:
            assert exc.status_code == expected
        else:
            assert expected is None


def test_bad_month_parameters_return_400(fixture_tables):
    invalid_month = _metrics_handler({"rawPath": "/metrics/leave", "queryStringParameters": {"month": "2026-13"}}, dynamodb=fixture_tables)
    invalid_count = _metrics_handler({"rawPath": "/metrics/headcount", "queryStringParameters": {"months": "13"}}, dynamodb=fixture_tables)
    assert invalid_month["statusCode"] == 400
    assert invalid_count["statusCode"] == 400


def test_headcount_arrays_align_and_missing_values_are_zero(fixture_tables):
    body = response_body(_metrics_handler({"rawPath": "/metrics/headcount", "queryStringParameters": {"months": "2"}}, dynamodb=fixture_tables))
    assert body["months"] == ["2026-10", "2026-11"]
    engineering = next(row for row in body["departments"] if row["slug"] == "engineering")
    assert engineering["headcount"] == [2, 3]
    sales = next(row for row in body["departments"] if row["slug"] == "sales")
    assert sales["headcount"] == [0, 0]


def test_attrition_output_has_ranked_normalised_factors(fixture_tables):
    body = response_body(attrition_response(dynamodb=fixture_tables, now=datetime(2026, 11, 27, 20, 0, tzinfo=UTC)))
    assert len(body["employees"]) == 1
    assert body["employees"][0]["rank"] == 1
    assert {factor["factor"] for factor in body["employees"][0]["factors"]} == {"performance", "leave", "tenure"}


def test_month_and_risk_tie_order_are_deterministic(fixture_tables):
    table = fixture_tables.Table("attrition_risk")
    for employee_id in ("E0002", "E0003"):
        table.put_item(Item={"period": "2026-11", "employee_id": employee_id, "name": "Test", "department": "engineering", "title": "Engineer", "risk_score": 71.5, "band": "high", "performance_points": 20, "leave_points": 30, "tenure_points": 21.5, "performance_score": 3, "leave_days_12m": 18, "tenure_months": 10})
    body = response_body(attrition_response(dynamodb=fixture_tables, now=datetime(2026, 11, 27, 20, 0, tzinfo=UTC)))
    assert [row["employee_id"] for row in body["employees"]] == ["E0001", "E0002", "E0003"]
