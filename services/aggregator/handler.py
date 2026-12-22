"""Idempotent 12-month workforce analytics aggregation Lambda."""

from __future__ import annotations

import importlib.util
import json
import logging
import os
import sys
from datetime import UTC, date, datetime, time
from decimal import Decimal
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import boto3

try:
    from .io import batch_put, scan_all
    from .metrics_funnel import calculate_recruitment_funnel
    from .metrics_headcount import calculate_headcount, month_keys
    from .metrics_leave import calculate_leave_utilisation
    from .risk import score_active_employees
except ImportError:  # Lambda packaging places handler and sibling modules at zip root.
    _io_spec = importlib.util.spec_from_file_location(
        "_wfa_dynamodb_io", Path(__file__).with_name("io.py")
    )
    if _io_spec is None or _io_spec.loader is None:
        raise RuntimeError("Unable to load aggregator IO helpers") from None
    _io_module = importlib.util.module_from_spec(_io_spec)
    _io_spec.loader.exec_module(_io_module)
    batch_put = _io_module.batch_put
    scan_all = _io_module.scan_all
    from metrics_funnel import calculate_recruitment_funnel
    from metrics_headcount import calculate_headcount, month_keys
    from metrics_leave import calculate_leave_utilisation
    from risk import score_active_employees

try:  # X-Ray: patch boto3 before any client is created.
    import services.shared.tracing  # noqa: F401
except ImportError:
    import shared.tracing  # noqa: F401

LOGGER = logging.getLogger(__name__)
LOGGER.setLevel(logging.INFO)
IST = ZoneInfo("Asia/Kolkata")
TTL_SECONDS = 7 * 24 * 60 * 60


def _parse_as_of(event: dict[str, Any]) -> date:
    if not isinstance(event, dict):
        raise ValueError("event must be an object")
    value = event.get("as_of")
    if value is None:
        return datetime.now(IST).date()
    if not isinstance(value, str):
        raise ValueError("as_of must be YYYY-MM-DD")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as error:
        raise ValueError("as_of must be YYYY-MM-DD") from error
    if parsed.isoformat() != value:
        raise ValueError("as_of must be YYYY-MM-DD")
    return parsed


def _iso_utc(value: datetime) -> str:
    if value.tzinfo is None:
        raise ValueError("timestamp must be timezone-aware")
    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _decimal(value: int | float) -> Decimal:
    return Decimal(str(value))


def _metric_rows(
    metrics: dict[str, dict[str, int | float]],
    updated_at: str,
) -> list[dict[str, Any]]:
    return [
        {
            "metric_name": metric_name,
            "date": month,
            "value": _decimal(value),
            "updated_at": updated_at,
        }
        for metric_name, series in metrics.items()
        for month, value in series.items()
    ]


def _table_name(environment_key: str, default: str) -> str:
    return os.environ.get(environment_key, default)


def run_aggregation(
    event: dict[str, Any] | None = None,
    *,
    dynamodb: Any | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    """Run the full deterministic aggregation; dependencies are injectable for moto."""
    payload = event if event is not None else {}
    as_of = _parse_as_of(payload)
    run_time = now or datetime.now(UTC)
    if run_time.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    run_time = run_time.astimezone(UTC)

    resource = dynamodb if dynamodb is not None else boto3.resource("dynamodb")
    employees = scan_all(
        resource.Table(_table_name("EMPLOYEES_TABLE", "wfa-dev-employees"))
    )
    leave_records = scan_all(
        resource.Table(_table_name("LEAVE_RECORDS_TABLE", "wfa-dev-leave_records"))
    )
    recruitment_events = scan_all(
        resource.Table(
            _table_name("RECRUITMENT_EVENTS_TABLE", "wfa-dev-recruitment_events")
        )
    )
    analytics_table = resource.Table(
        _table_name("ANALYTICS_TABLE", "wfa-dev-analytics")
    )
    risk_table = resource.Table(
        _table_name("ATTRITION_RISK_TABLE", "wfa-dev-attrition_risk")
    )

    months = month_keys(as_of, 12)
    metrics: dict[str, dict[str, int | float]] = {}
    metrics.update(calculate_headcount(employees, months))
    metrics.update(
        calculate_leave_utilisation(employees, leave_records, months)
    )
    metrics.update(calculate_recruitment_funnel(recruitment_events, months))

    risks = score_active_employees(employees, leave_records, as_of)
    risk_counts = {band: 0 for band in ("low", "medium", "high")}
    for row in risks:
        risk_counts[row["band"]] += 1
    current_month = as_of.strftime("%Y-%m")
    for band, count in risk_counts.items():
        metrics[f"risk_band_{band}"] = {current_month: count}

    stable_timestamp = _iso_utc(
        datetime.combine(as_of, time.min, tzinfo=UTC)
    )
    analytics_rows = _metric_rows(metrics, stable_timestamp)
    risk_rows = [
        {
            **row,
            "period": current_month,
            "risk_score": _decimal(row["risk_score"]),
            "performance_points": _decimal(row["performance_points"]),
            "leave_points": _decimal(row["leave_points"]),
            "tenure_points": _decimal(row["tenure_points"]),
            "computed_at": stable_timestamp,
        }
        for row in risks
    ]

    analytics_written = batch_put(analytics_table, analytics_rows)
    risks_written = batch_put(risk_table, risk_rows)

    epoch_seconds = int(run_time.timestamp())
    run_stamp = run_time.replace(second=0, microsecond=0)
    success_row = {
        "metric_name": "sys_aggregator_last_success",
        "date": run_stamp.strftime("%Y-%m-%dT%H:%MZ"),
        "value": Decimal(epoch_seconds),
        "updated_at": _iso_utc(run_time),
        "ttl": epoch_seconds + TTL_SECONDS,
    }
    batch_put(analytics_table, [success_row])

    emf = {
        "_aws": {
            "Timestamp": epoch_seconds * 1000,
            "CloudWatchMetrics": [
                {
                    "Namespace": "WorkforceAnalytics",
                    "Dimensions": [["Service"]],
                    "Metrics": [
                        {"Name": "EmployeesProcessed", "Unit": "Count"},
                        {"Name": "MetricsWritten", "Unit": "Count"},
                        {"Name": "AggregatorSuccess", "Unit": "Count"},
                    ],
                }
            ],
        },
        "Service": "aggregator",
        "EmployeesProcessed": len(employees),
        "MetricsWritten": analytics_written,
        "AggregatorSuccess": 1,
    }
    # CloudWatch only extracts Embedded Metric Format when the log line is pure
    # JSON; the Lambda logging handler would prefix it with level and request id.
    sys.stdout.write(json.dumps(emf, separators=(",", ":")) + "\n")

    return {
        "status": "ok",
        "as_of": as_of.isoformat(),
        "months_processed": len(months),
        "metrics_written": analytics_written,
        "risk_rows_written": risks_written,
    }


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    """AWS Lambda entrypoint."""
    del context
    return run_aggregation(event)
