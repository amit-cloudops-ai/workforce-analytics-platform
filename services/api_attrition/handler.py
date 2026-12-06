"""Top-ten attrition-risk read API."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key

try:
    from services.shared.auth import AuthorizationError, require_group
    from services.shared.http import error, ok
except ImportError:  # Lambda zip layout
    from shared.auth import AuthorizationError, require_group
    from shared.http import error, ok

LOGGER = logging.getLogger(__name__)


def _query_all(table: Any, period: str) -> list[dict[str, Any]]:
    result_rows: list[dict[str, Any]] = []
    request: dict[str, Any] = {"KeyConditionExpression": Key("period").eq(period)}
    while True:
        response = table.query(**request)
        result_rows.extend(response.get("Items", []))
        last_key = response.get("LastEvaluatedKey")
        if not last_key:
            return result_rows
        request["ExclusiveStartKey"] = last_key


def _latest_period(table: Any) -> str:
    result = table.scan(ProjectionExpression="#p", ExpressionAttributeNames={"#p": "period"})
    periods = [str(row["period"]) for row in result.get("Items", []) if row.get("period")]
    while result.get("LastEvaluatedKey"):
        result = table.scan(ProjectionExpression="#p", ExpressionAttributeNames={"#p": "period"}, ExclusiveStartKey=result["LastEvaluatedKey"])
        periods.extend(str(row["period"]) for row in result.get("Items", []) if row.get("period"))
    return max(periods) if periods else datetime.now(UTC).strftime("%Y-%m")


def _response(*, dynamodb: Any | None = None, now: datetime | None = None) -> dict[str, Any]:
    resource = dynamodb if dynamodb is not None else boto3.resource("dynamodb")
    table = resource.Table(os.environ.get("ATTRITION_RISK_TABLE", "wfa-dev-attrition_risk"))
    period = _latest_period(table)
    rows = _query_all(table, period)
    rows.sort(key=lambda row: (-float(row.get("risk_score", 0)), str(row.get("employee_id", ""))))
    employees = []
    for rank, row in enumerate(rows[:10], start=1):
        employees.append({
            "rank": rank,
            "employee_id": str(row["employee_id"]),
            "name": str(row["name"]),
            "department": str(row["department"]),
            "title": str(row["title"]),
            "risk_score": float(row["risk_score"]),
            "band": str(row["band"]),
            "factors": [
                {"factor": "performance", "input": {"performance_score": int(row["performance_score"])}, "weighted_points": float(row["performance_points"])},
                {"factor": "leave", "input": {"leave_days_12m": int(row["leave_days_12m"])}, "weighted_points": float(row["leave_points"])},
                {"factor": "tenure", "input": {"tenure_months": int(row["tenure_months"])}, "weighted_points": float(row["tenure_points"])},
            ],
        })
    distribution = {band: sum(1 for row in rows if row.get("band") == band) for band in ("low", "medium", "high")}
    generated = (now or datetime.now(UTC)).astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    return ok({"period": period, "thresholds": {"low_max": 39.9, "medium_max": 64.9}, "distribution": distribution, "employees": employees, "generated_at": generated})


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
