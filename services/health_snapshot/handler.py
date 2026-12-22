"""Scheduled CloudWatch health snapshot writer for the dashboard."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

import boto3

try:  # X-Ray: patch boto3 before any client is created.
    import services.shared.tracing  # noqa: F401
except ImportError:
    import shared.tracing  # noqa: F401

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)
TTL_SECONDS = 7 * 24 * 60 * 60
METRIC_NAMES = (
    "sys_api_requests",
    "sys_api_5xx",
    "sys_lambda_errors",
    "sys_lambda_invocations",
)


def _bucket_end(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    current = value.astimezone(UTC)
    bucket_minute = (current.minute // 15) * 15
    return current.replace(minute=bucket_minute, second=0, microsecond=0)


def _metric_query(
    query_id: str,
    namespace: str,
    metric_name: str,
    dimensions: list[dict[str, str]],
) -> dict[str, Any]:
    return {
        "Id": query_id,
        "MetricStat": {
            "Metric": {
                "Namespace": namespace,
                "MetricName": metric_name,
                "Dimensions": dimensions,
            },
            "Period": 60,
            "Stat": "Sum",
        },
        "ReturnData": True,
    }


def _build_queries(
    api_id: str,
    api_stage: str,
    lambda_function_names: list[str],
) -> tuple[list[dict[str, Any]], dict[str, tuple[str, str | None]]]:
    api_dimensions = [
        {"Name": "ApiId", "Value": api_id},
        {"Name": "Stage", "Value": api_stage},
    ]
    queries = [
        _metric_query("api_requests", "AWS/ApiGateway", "Count", api_dimensions),
        _metric_query("api_5xx", "AWS/ApiGateway", "5xx", api_dimensions),
    ]
    query_map: dict[str, tuple[str, str | None]] = {
        "api_requests": ("sys_api_requests", None),
        "api_5xx": ("sys_api_5xx", None),
    }
    for index, function_name in enumerate(sorted(set(lambda_function_names))):
        errors_id = f"lambda_errors_{index}"
        invocations_id = f"lambda_invocations_{index}"
        dimensions = [{"Name": "FunctionName", "Value": function_name}]
        queries.extend(
            [
                _metric_query(errors_id, "AWS/Lambda", "Errors", dimensions),
                _metric_query(invocations_id, "AWS/Lambda", "Invocations", dimensions),
            ]
        )
        query_map[errors_id] = ("sys_lambda_errors", function_name)
        query_map[invocations_id] = ("sys_lambda_invocations", function_name)
    return queries, query_map


def _sum_metric_results(
    results: list[dict[str, Any]],
    query_map: dict[str, tuple[str, str | None]],
) -> dict[str, Decimal]:
    totals = {name: Decimal("0") for name in METRIC_NAMES}
    seen_ids: set[str] = set()
    for result in results:
        query_id = result.get("Id")
        if query_id not in query_map:
            LOGGER.warning("Ignoring unexpected CloudWatch metric result id: %s", query_id)
            continue
        status = result.get("StatusCode", "Complete")
        if status != "Complete":
            raise RuntimeError(
                f"CloudWatch metric query {query_id} returned status {status}"
            )
        seen_ids.add(query_id)
        metric_name, _function_name = query_map[query_id]
        totals[metric_name] += sum(
            (Decimal(str(value)) for value in result.get("Values", [])),
            start=Decimal("0"),
        )
    missing_ids = set(query_map) - seen_ids
    if missing_ids:
        raise RuntimeError(
            f"CloudWatch response omitted metric query results: {sorted(missing_ids)}"
        )
    return totals


def run_snapshot(
    *,
    cloudwatch: Any,
    dynamodb: Any,
    analytics_table_name: str,
    api_id: str,
    api_stage: str,
    lambda_function_names: list[str],
    now: datetime | None = None,
) -> dict[str, Any]:
    """Fetch one non-overlapping 15-minute CloudWatch window and persist four TTL-backed rows."""
    if not api_id or not api_stage:
        raise ValueError("API_ID and API_STAGE must be configured")
    functions = sorted(set(name.strip() for name in lambda_function_names if name.strip()))
    if not functions:
        raise ValueError("LAMBDA_FUNCTION_NAMES must contain at least one function")

    end_time = _bucket_end(now or datetime.now(UTC))
    start_time = end_time - timedelta(minutes=15)
    queries, query_map = _build_queries(api_id, api_stage, functions)

    response = cloudwatch.get_metric_data(
        MetricDataQueries=queries,
        StartTime=start_time,
        EndTime=end_time,
        ScanBy="TimestampAscending",
    )
    if response.get("NextToken"):
        raise RuntimeError("CloudWatch metric response was paginated; refusing partial snapshot")
    totals = _sum_metric_results(response.get("MetricDataResults", []), query_map)
    timestamp = end_time.strftime("%Y-%m-%dT%H:%MZ")
    epoch_seconds = int(end_time.timestamp())
    table = dynamodb.Table(analytics_table_name)

    for metric_name, value in totals.items():
        table.put_item(
            Item={
                "metric_name": metric_name,
                "date": timestamp,
                "value": value,
                "updated_at": end_time.isoformat().replace("+00:00", "Z"),
                "ttl": epoch_seconds + TTL_SECONDS,
            }
        )

    result = {
        "status": "ok",
        "window_minutes": 15,
        "timestamp": timestamp,
        "metrics_written": len(totals),
    }
    LOGGER.info("Health snapshot completed: %s", result)
    return result


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entrypoint."""
    del context
    scheduled_time = event.get("scheduled_time")
    snapshot_time = (
        datetime.fromisoformat(scheduled_time.replace("Z", "+00:00"))
        if scheduled_time
        else datetime.now(UTC)
    )
    function_names = os.environ.get("LAMBDA_FUNCTION_NAMES", "").split(",")
    return run_snapshot(
        cloudwatch=boto3.client("cloudwatch"),
        dynamodb=boto3.resource("dynamodb"),
        analytics_table_name=os.environ["ANALYTICS_TABLE"],
        api_id=os.environ["API_ID"],
        api_stage=os.environ.get("API_STAGE", "$default"),
        lambda_function_names=function_names,
        now=snapshot_time,
    )
