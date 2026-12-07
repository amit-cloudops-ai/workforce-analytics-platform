"""Unit and Moto tests for the scheduled health snapshot Lambda."""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

import boto3
import pytest
from moto import mock_aws

from services.health_snapshot import handler
from services.health_snapshot.handler import run_snapshot


class StubCloudWatch:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def get_metric_data(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(kwargs)
        return {
            "MetricDataResults": [
                {"Id": "api_requests", "Values": [12, 8]},
                {"Id": "api_5xx", "Values": [1]},
                {"Id": "lambda_errors_0", "Values": [2]},
                {"Id": "lambda_invocations_0", "Values": [20, 30]},
                {"Id": "lambda_errors_1", "Values": [0]},
                {"Id": "lambda_invocations_1", "Values": [10]},
            ]
        }


@mock_aws
def test_snapshot_batches_cloudwatch_metrics_and_writes_four_ttl_rows() -> None:
    dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
    table = dynamodb.create_table(
        TableName="analytics",
        KeySchema=[
            {"AttributeName": "metric_name", "KeyType": "HASH"},
            {"AttributeName": "date", "KeyType": "RANGE"},
        ],
        AttributeDefinitions=[
            {"AttributeName": "metric_name", "AttributeType": "S"},
            {"AttributeName": "date", "AttributeType": "S"},
        ],
        ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
    )
    table.wait_until_exists()
    cloudwatch = StubCloudWatch()
    now = datetime(2026, 12, 7, 8, 17, 42, tzinfo=UTC)

    result = run_snapshot(
        cloudwatch=cloudwatch,
        dynamodb=dynamodb,
        analytics_table_name="analytics",
        api_id="abc123",
        api_stage="$default",
        lambda_function_names=["wfa-dev-api-metrics", "wfa-dev-aggregator"],
        now=now,
    )

    assert result == {
        "status": "ok",
        "window_minutes": 15,
        "timestamp": "2026-12-07T08:15Z",
        "metrics_written": 4,
    }
    assert len(cloudwatch.calls) == 1
    request = cloudwatch.calls[0]
    assert request["StartTime"] == datetime(2026, 12, 7, 8, 0, tzinfo=UTC)
    assert request["EndTime"] == datetime(2026, 12, 7, 8, 15, tzinfo=UTC)
    assert len(request["MetricDataQueries"]) == 6

    rows = {row["metric_name"]: row for row in table.scan()["Items"]}
    assert set(rows) == {
        "sys_api_requests",
        "sys_api_5xx",
        "sys_lambda_errors",
        "sys_lambda_invocations",
    }
    assert rows["sys_api_requests"]["value"] == Decimal("20")
    assert rows["sys_api_5xx"]["value"] == Decimal("1")
    assert rows["sys_lambda_errors"]["value"] == Decimal("2")
    assert rows["sys_lambda_invocations"]["value"] == Decimal("60")
    expected_ttl = (
        int(datetime(2026, 12, 7, 8, 15, tzinfo=UTC).timestamp())
        + 7 * 24 * 60 * 60
    )
    assert all(row["ttl"] == expected_ttl for row in rows.values())



def test_lambda_handler_uses_scheduler_time_for_idempotent_retries(monkeypatch) -> None:
    monkeypatch.setenv("ANALYTICS_TABLE", "analytics")
    monkeypatch.setenv("API_ID", "abc123")
    monkeypatch.setenv("API_STAGE", "$default")
    monkeypatch.setenv("LAMBDA_FUNCTION_NAMES", "wfa-dev-aggregator")
    monkeypatch.setattr(handler.boto3, "client", lambda service: object())
    monkeypatch.setattr(handler.boto3, "resource", lambda service: object())
    captured: dict[str, Any] = {}

    def fake_run_snapshot(**kwargs: Any) -> dict[str, Any]:
        captured.update(kwargs)
        return {"status": "ok"}

    monkeypatch.setattr(handler, "run_snapshot", fake_run_snapshot)
    result = handler.lambda_handler(
        {"scheduled_time": "2026-12-07T08:17:00Z"},
        None,
    )

    assert result == {"status": "ok"}
    assert captured["now"] == datetime(2026, 12, 7, 8, 17, tzinfo=UTC)


def test_snapshot_rejects_missing_api_dimensions_before_calling_cloudwatch() -> None:
    cloudwatch = StubCloudWatch()
    with pytest.raises(ValueError, match="API_ID and API_STAGE"):
        run_snapshot(
            cloudwatch=cloudwatch,
            dynamodb=object(),
            analytics_table_name="analytics",
            api_id="",
            api_stage="$default",
            lambda_function_names=["wfa-dev-api-metrics"],
        )
    assert cloudwatch.calls == []


def test_snapshot_rejects_empty_lambda_list_before_calling_cloudwatch() -> None:
    cloudwatch = StubCloudWatch()
    with pytest.raises(ValueError, match="LAMBDA_FUNCTION_NAMES"):
        run_snapshot(
            cloudwatch=cloudwatch,
            dynamodb=object(),
            analytics_table_name="analytics",
            api_id="abc123",
            api_stage="$default",
            lambda_function_names=[],
        )
    assert cloudwatch.calls == []



def test_snapshot_rejects_partial_cloudwatch_results_without_writing() -> None:
    class PartialCloudWatch:
        def get_metric_data(self, **kwargs: Any) -> dict[str, Any]:
            del kwargs
            return {
                "MetricDataResults": [
                    {"Id": "api_requests", "StatusCode": "PartialData", "Values": [5]}
                ]
            }

    class FakeDynamoDB:
        def Table(self, name: str) -> Any:
            raise AssertionError(f"DynamoDB must not be accessed for partial data: {name}")

    with pytest.raises(RuntimeError, match="returned status PartialData"):
        run_snapshot(
            cloudwatch=PartialCloudWatch(),
            dynamodb=FakeDynamoDB(),
            analytics_table_name="analytics",
            api_id="abc123",
            api_stage="$default",
            lambda_function_names=["wfa-dev-api-metrics"],
            now=datetime(2026, 12, 7, 8, 17, tzinfo=UTC),
        )



def test_snapshot_rejects_missing_cloudwatch_query_results() -> None:
    class MissingCloudWatch:
        def get_metric_data(self, **kwargs: Any) -> dict[str, Any]:
            del kwargs
            return {
                "MetricDataResults": [
                    {"Id": "api_requests", "StatusCode": "Complete", "Values": [5]}
                ]
            }

    class FakeDynamoDB:
        def Table(self, name: str) -> Any:
            raise AssertionError(f"DynamoDB must not be accessed for missing data: {name}")

    with pytest.raises(RuntimeError, match="omitted metric query results"):
        run_snapshot(
            cloudwatch=MissingCloudWatch(),
            dynamodb=FakeDynamoDB(),
            analytics_table_name="analytics",
            api_id="abc123",
            api_stage="$default",
            lambda_function_names=["wfa-dev-api-metrics"],
            now=datetime(2026, 12, 7, 8, 17, tzinfo=UTC),
        )


def test_snapshot_deduplicates_lambda_names_and_sums_all_function_metrics() -> None:
    class SingleMetricCloudWatch:
        def __init__(self) -> None:
            self.calls: list[dict[str, Any]] = []

        def get_metric_data(self, **kwargs: Any) -> dict[str, Any]:
            self.calls.append(kwargs)
            return {
                "MetricDataResults": [
                    {"Id": "api_requests", "Values": [5]},
                    {"Id": "api_5xx", "Values": []},
                    {"Id": "lambda_errors_0", "Values": [1]},
                    {"Id": "lambda_invocations_0", "Values": [4]},
                ]
            }

    class FakeTable:
        def __init__(self) -> None:
            self.items: list[dict[str, Any]] = []

        def put_item(self, *, Item: dict[str, Any]) -> None:
            self.items.append(Item)

    class FakeDynamoDB:
        def __init__(self) -> None:
            self.table = FakeTable()

        def Table(self, name: str) -> FakeTable:
            assert name == "analytics"
            return self.table

    cloudwatch = SingleMetricCloudWatch()
    db = FakeDynamoDB()
    run_snapshot(
        cloudwatch=cloudwatch,
        dynamodb=db,
        analytics_table_name="analytics",
        api_id="abc123",
        api_stage="$default",
        lambda_function_names=["wfa-dev-api-metrics", "wfa-dev-api-metrics"],
        now=datetime(2026, 12, 7, 8, 17, tzinfo=UTC),
    )
    assert len(cloudwatch.calls) == 1
    assert len(cloudwatch.calls[0]["MetricDataQueries"]) == 4
    assert len(db.table.items) == 4
    assert db.table.items[0]["value"] == Decimal("5")
