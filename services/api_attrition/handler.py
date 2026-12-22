"""Top-ten attrition-risk read API."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Any
from zoneinfo import ZoneInfo

import boto3
from boto3.dynamodb.conditions import Key

try:
    from services.shared.auth import AuthorizationError, require_group
    from services.shared.http import error, ok
except ImportError:
    from shared.auth import AuthorizationError, require_group
    from shared.http import error, ok

try:  # X-Ray: patch boto3 before any client is created.
    import services.shared.tracing  # noqa: F401
except ImportError:
    import shared.tracing  # noqa: F401

LOGGER = logging.getLogger(__name__)
IST = ZoneInfo("Asia/Kolkata")


def _query_all(table: Any, period: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    request: dict[str, Any] = {"KeyConditionExpression": Key("period").eq(period)}
    while True:
        result = table.query(**request)
        rows.extend(result.get("Items", []))
        key = result.get("LastEvaluatedKey")
        if not key:
            return rows
        request["ExclusiveStartKey"] = key


def _now_utc() -> datetime:
    return datetime.now(UTC)


def _response(
    *,
    dynamodb: Any | None = None,
    now: datetime | None = None,
    period: str | None = None,
) -> dict[str, Any]:
    current = now or _now_utc()
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    # The aggregator's reference date and schedule use Asia/Kolkata.
    # Querying the current business month preserves the documented Query-only
    # permission and avoids a full-table Scan to discover the latest period.
    period = period or current.astimezone(IST).strftime("%Y-%m")
    resource = dynamodb if dynamodb is not None else boto3.resource("dynamodb")
    table = resource.Table(os.environ.get("ATTRITION_RISK_TABLE", "wfa-dev-attrition_risk"))
    analytics = resource.Table(os.environ.get("ANALYTICS_TABLE", "wfa-dev-analytics"))
    rows = _query_all(table, period)
    rows.sort(key=lambda row: (-float(row.get("risk_score", 0)), str(row.get("employee_id", ""))))
    employees = [{
        "rank": rank,
        "employee_id": str(row["employee_id"]),
        "name": str(row["name"]),
        "department": str(row["department"]),
        "title": str(row["title"]),
        "risk_score": float(row["risk_score"]),
        "band": str(row["band"]),
        "factors": [
            {
                "factor": "performance",
                "input": {"performance_score": int(row["performance_score"])},
                "weighted_points": float(row["performance_points"]),
            },
            {
                "factor": "leave",
                "input": {"leave_days_12m": int(row["leave_days_12m"])},
                "weighted_points": float(row["leave_points"]),
            },
            {
                "factor": "tenure",
                "input": {"tenure_months": int(row["tenure_months"])},
                "weighted_points": float(row["tenure_points"]),
            },
        ],
    } for rank, row in enumerate(rows[:10], start=1)]
    # Aggregator-owned risk_band_* metrics are the dashboard distribution
    # source of truth. Keep the detailed employee ranking sourced from
    # attrition_risk, as defined by the data model.
    distribution: dict[str, int] = {}
    for band in ("low", "medium", "high"):
        result = analytics.query(
            KeyConditionExpression=(
                Key("metric_name").eq(f"risk_band_{band}")
                & Key("date").eq(period)
            ),
            Limit=1,
        )
        items = result.get("Items", [])
        if not items:
            raise ValueError(f"Missing risk_band_{band} metric for {period}")
        distribution[band] = int(items[0]["value"])
    generated = current.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return ok({
        "period": period,
        "thresholds": {"low_max": 39.9, "medium_max": 64.9},
        "distribution": distribution,
        "employees": employees,
        "generated_at": generated,
    })


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    del context
    try:
        require_group(event)
    except AuthorizationError as exc:
        return error(exc.code, exc.message, exc.status_code)
    try:
        return _response()
    except Exception:
        LOGGER.exception("Attrition API request failed")
        return error("internal_error", "An unexpected error occurred", 500)
