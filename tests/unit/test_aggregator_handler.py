"""Moto integration and retry tests for the aggregation handler."""

from __future__ import annotations

import sys
from datetime import date, datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from data.seed import generate_dataset  # noqa: E402
from services.aggregator.handler import run_aggregation  # noqa: E402
from services.aggregator.io import batch_put, scan_all  # noqa: E402


def _create_table(
    dynamodb: Any,
    name: str,
    partition_key: str,
    sort_key: str | None = None,
) -> Any:
    key_schema = [{"AttributeName": partition_key, "KeyType": "HASH"}]
    attributes = [{"AttributeName": partition_key, "AttributeType": "S"}]
    if sort_key:
        key_schema.append({"AttributeName": sort_key, "KeyType": "RANGE"})
        attributes.append({"AttributeName": sort_key, "AttributeType": "S"})
    table = dynamodb.create_table(
        TableName=name,
        KeySchema=key_schema,
        AttributeDefinitions=attributes,
        ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
    )
    table.wait_until_exists()
    return table


def _snapshot(table: Any, keys: tuple[str, ...]) -> list[dict[str, Any]]:
    rows = table.scan()["Items"]
    return sorted(rows, key=lambda row: tuple(row[key] for key in keys))


@mock_aws
def test_aggregator_writes_twelve_month_metrics_risk_and_success_row(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
    source_tables = {
        "employees": _create_table(dynamodb, "employees", "employee_id"),
        "leave_records": _create_table(
            dynamodb, "leave_records", "employee_id", "leave_start"
        ),
        "recruitment_events": _create_table(
            dynamodb, "recruitment_events", "month", "candidate_id"
        ),
    }
    analytics = _create_table(dynamodb, "analytics", "metric_name", "date")
    risk = _create_table(dynamodb, "attrition_risk", "period", "employee_id")

    for key, table in source_tables.items():
        monkeypatch.setenv(
            {
                "employees": "EMPLOYEES_TABLE",
                "leave_records": "LEAVE_RECORDS_TABLE",
                "recruitment_events": "RECRUITMENT_EVENTS_TABLE",
            }[key],
            table.name,
        )
    monkeypatch.setenv("ANALYTICS_TABLE", analytics.name)
    monkeypatch.setenv("ATTRITION_RISK_TABLE", risk.name)

    dataset = generate_dataset(date(2026, 11, 27))
    for table_name, rows in dataset.items():
        with source_tables[table_name].batch_writer() as writer:
            for row in rows:
                writer.put_item(Item=row)

    fixed_now = datetime(2026, 11, 27, 20, 0, tzinfo=timezone.utc)
    result = run_aggregation(
        {"as_of": "2026-11-27"}, dynamodb=dynamodb, now=fixed_now
    )

    assert result == {
        "status": "ok",
        "as_of": "2026-11-27",
        "months_processed": 12,
        "metrics_written": 579,
        "risk_rows_written": 80,
    }

    analytics_rows = _snapshot(analytics, ("metric_name", "date"))
    risk_rows = _snapshot(risk, ("period", "employee_id"))
    assert len(analytics_rows) == 580  # 579 metrics + aggregator success marker
    assert len(risk_rows) == 80
    assert any(
        row["metric_name"] == "headcount_total" and row["date"] == "2026-11"
        for row in analytics_rows
    )
    assert any(
        row["metric_name"] == "leave_util_3mo_avg_engineering"
        and row["date"] == "2026-11"
        for row in analytics_rows
    )
    assert any(
        row["metric_name"] == "funnel_joined" and row["date"] == "2026-11"
        for row in analytics_rows
    )
    success = next(
        row for row in analytics_rows
        if row["metric_name"] == "sys_aggregator_last_success"
    )
    assert success["ttl"] == int(fixed_now.timestamp()) + 7 * 24 * 60 * 60
    assert all(row["band"] in {"low", "medium", "high"} for row in risk_rows)


@mock_aws
def test_aggregator_is_idempotent_for_same_as_of_and_run_timestamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
    names = {
        "EMPLOYEES_TABLE": "employees",
        "LEAVE_RECORDS_TABLE": "leave_records",
        "RECRUITMENT_EVENTS_TABLE": "recruitment_events",
        "ANALYTICS_TABLE": "analytics",
        "ATTRITION_RISK_TABLE": "attrition_risk",
    }
    for env_name, table_name in names.items():
        monkeypatch.setenv(env_name, table_name)
    employees = _create_table(dynamodb, "employees", "employee_id")
    leave = _create_table(dynamodb, "leave_records", "employee_id", "leave_start")
    recruitment = _create_table(dynamodb, "recruitment_events", "month", "candidate_id")
    analytics = _create_table(dynamodb, "analytics", "metric_name", "date")
    risk = _create_table(dynamodb, "attrition_risk", "period", "employee_id")
    dataset = generate_dataset()
    for table, key in (
        (employees, "employees"),
        (leave, "leave_records"),
        (recruitment, "recruitment_events"),
    ):
        with table.batch_writer() as writer:
            for row in dataset[key]:
                writer.put_item(Item=row)

    fixed_now = datetime(2026, 11, 27, 20, 0, tzinfo=timezone.utc)
    run_aggregation({"as_of": "2026-11-27"}, dynamodb=dynamodb, now=fixed_now)
    first_analytics = _snapshot(analytics, ("metric_name", "date"))
    first_risk = _snapshot(risk, ("period", "employee_id"))
    run_aggregation({"as_of": "2026-11-27"}, dynamodb=dynamodb, now=fixed_now)

    assert _snapshot(analytics, ("metric_name", "date")) == first_analytics
    assert _snapshot(risk, ("period", "employee_id")) == first_risk


def test_batch_put_retries_unprocessed_items_with_exponential_backoff():
    class StubClient:
        def __init__(self) -> None:
            self.calls = 0

        def batch_write_item(self, RequestItems: dict[str, Any]) -> dict[str, Any]:
            self.calls += 1
            if self.calls == 1:
                return {"UnprocessedItems": RequestItems}
            return {"UnprocessedItems": {}}

    client = StubClient()
    table = SimpleNamespace(name="test-table", meta=SimpleNamespace(client=client))
    delays: list[float] = []
    written = batch_put(
        table, [{"id": "1"}, {"id": "2"}], sleep=delays.append
    )
    assert written == 2
    assert client.calls == 2
    assert delays == [0.1]


def test_batch_put_fails_loudly_after_bounded_retries():
    class StubClient:
        def batch_write_item(self, RequestItems: dict[str, Any]) -> dict[str, Any]:
            return {"UnprocessedItems": RequestItems}

    table = SimpleNamespace(name="test-table", meta=SimpleNamespace(client=StubClient()))
    delays: list[float] = []
    with pytest.raises(RuntimeError, match="after 2 attempts"):
        batch_put(
            table, [{"id": "1"}], max_attempts=2, sleep=delays.append
        )
    assert delays == [0.1]


def test_scan_all_follows_pagination():
    class StubTable:
        def __init__(self) -> None:
            self.calls = 0

        def scan(self, **kwargs: Any) -> dict[str, Any]:
            self.calls += 1
            if self.calls == 1:
                return {"Items": [{"id": "1"}], "LastEvaluatedKey": {"id": "1"}}
            assert kwargs == {"ExclusiveStartKey": {"id": "1"}}
            return {"Items": [{"id": "2"}]}

    table = StubTable()
    assert scan_all(table) == [{"id": "1"}, {"id": "2"}]
    assert table.calls == 2


@mock_aws
def test_invalid_as_of_fails_before_any_table_access():
    dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
    with pytest.raises(ValueError, match="as_of must be YYYY-MM-DD"):
        run_aggregation({"as_of": "27-11-2026"}, dynamodb=dynamodb)
