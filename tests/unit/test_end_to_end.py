"""Seed -> aggregate -> health snapshot -> all six routes, against mocked AWS."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import boto3
import pytest
import yaml
from jsonschema import Draft202012Validator
from moto import mock_aws

from data.seed import generate_dataset, write_dataset
from services.aggregator.handler import lambda_handler as aggregate
from services.api_attrition.handler import lambda_handler as attrition_api
from services.api_metrics.handler import lambda_handler as metrics_api
from services.api_org.handler import lambda_handler as org_api
from services.health_snapshot.handler import lambda_handler as snapshot

ROOT = Path(__file__).resolve().parents[2]
SPEC = yaml.safe_load((ROOT / "docs" / "openapi.yaml").read_text(encoding="utf-8"))
TABLES = {
    "EMPLOYEES_TABLE": ("employees", "employee_id", None),
    "LEAVE_RECORDS_TABLE": ("leave-records", "employee_id", "leave_start"),
    "RECRUITMENT_EVENTS_TABLE": ("recruitment-events", "month", "candidate_id"),
    "ANALYTICS_TABLE": ("analytics", "metric_name", "date"),
    "ATTRITION_RISK_TABLE": ("attrition-risk", "period", "employee_id"),
}
ROUTES = (
    ("/metrics/headcount", metrics_api),
    ("/metrics/leave", metrics_api),
    ("/metrics/funnel", metrics_api),
    ("/system/health", metrics_api),
    ("/attrition/top10", attrition_api),
    ("/org/tree", org_api),
)


def _event(path: str, groups: str) -> dict:
    return {
        "rawPath": path,
        "queryStringParameters": None,
        "requestContext": {"authorizer": {"jwt": {"claims": {"cognito:groups": groups}}}},
    }


def _schema(path: str) -> dict:
    content = SPEC["paths"][path]["get"]["responses"]["200"]["content"]
    return {**content["application/json"]["schema"], "components": SPEC["components"]}


@mock_aws
def test_deployed_data_flow_serves_all_six_routes(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("AWS_DEFAULT_REGION", "ap-south-1")
    dynamodb = boto3.resource("dynamodb")
    tables = {}
    for variable, (name, hash_key, range_key) in TABLES.items():
        keys = [(hash_key, "HASH")] + ([(range_key, "RANGE")] if range_key else [])
        tables[name] = dynamodb.create_table(
            TableName=f"wfa-dev-{name}",
            KeySchema=[{"AttributeName": k, "KeyType": t} for k, t in keys],
            AttributeDefinitions=[{"AttributeName": k, "AttributeType": "S"} for k, _ in keys],
            BillingMode="PAY_PER_REQUEST",
        )
        monkeypatch.setenv(variable, f"wfa-dev-{name}")
    monkeypatch.setenv("API_ID", "abc123")
    monkeypatch.setenv("API_STAGE", "$default")
    monkeypatch.setenv("LAMBDA_FUNCTION_NAMES", "wfa-dev-aggregator,wfa-dev-api-org")

    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    write_dataset(
        {
            "employees": tables["employees"],
            "leave_records": tables["leave-records"],
            "recruitment_events": tables["recruitment-events"],
        },
        generate_dataset(today),
        as_of=today,
    )

    aggregate({}, None)
    emf_lines = [line for line in capsys.readouterr().out.splitlines() if '"_aws"' in line]
    assert len(emf_lines) == 1
    assert json.loads(emf_lines[0])["AggregatorSuccess"] == 1

    earlier = datetime.now(UTC) - timedelta(minutes=1)
    result = snapshot({"scheduled_time": earlier.strftime("%Y-%m-%dT%H:%M:%SZ")}, None)
    assert result["metrics_written"] == 4

    bodies = {}
    for path, handler in ROUTES:
        response = handler(_event(path, "[HR_Admin]"), None)
        assert response["statusCode"] == 200, (path, response["body"])
        bodies[path] = json.loads(response["body"])
        Draft202012Validator(_schema(path)).validate(bodies[path])
        assert handler(_event(path, "[Employee]"), None)["statusCode"] == 403

    # Seeding with today's date must leave the latest month populated.
    assert bodies["/metrics/funnel"]["stages"][0]["count"] > 0
    assert bodies["/metrics/headcount"]["totals"]["headcount"][-1] == 80
    assert len(bodies["/attrition/top10"]["employees"]) == 10
    assert bodies["/org/tree"]["employee_count"] == 80
    assert bodies["/system/health"]["aggregator"]["status"] == "ok"
