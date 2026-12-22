"""Read-only metrics and health API Lambda handler."""

from __future__ import annotations

import logging
import os
import re
from datetime import UTC, datetime, timedelta
from typing import Any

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
DEPARTMENTS = (
    ("engineering", "Engineering"), ("product", "Product"),
    ("design", "Design"), ("sales", "Sales"), ("marketing", "Marketing"),
    ("hr", "HR"), ("finance", "Finance"), ("operations", "Operations"),
)
STAGES = ("received", "shortlisted", "interviewed", "offered", "joined")
MONTH_RE = re.compile("^[0-9]{4}-(?:0[1-9]|1[0-2])$")


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _month_index(value: str) -> int:
    if not isinstance(value, str) or MONTH_RE.fullmatch(value) is None:
        raise ValueError("month must be a valid YYYY-MM calendar month")
    year, month = (int(part) for part in value.split("-"))
    if year < 1:
        raise ValueError("month year must be between 0001 and 9999")
    return year * 12 + month - 1


def _month_key(index: int) -> str:
    return f"{index // 12:04d}-{(index % 12) + 1:02d}"


def _query_series(
    table: Any,
    metric_name: str,
    *,
    start: str | None = None,
    end: str | None = None,
    descending: bool = False,
) -> list[dict[str, Any]]:
    condition = Key("metric_name").eq(metric_name)
    if start is not None and end is not None:
        condition = condition & Key("date").between(start, end)
    elif start is not None:
        condition = condition & Key("date").gte(start)
    elif end is not None:
        condition = condition & Key("date").lte(end)
    rows: list[dict[str, Any]] = []
    request: dict[str, Any] = {
        "KeyConditionExpression": condition,
        "ScanIndexForward": not descending,
    }
    while True:
        result = table.query(**request)
        rows.extend(result.get("Items", []))
        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            return rows
        request["ExclusiveStartKey"] = last_key


def _query_latest_row(table: Any, metric_name: str) -> dict[str, Any] | None:
    result = table.query(
        KeyConditionExpression=Key("metric_name").eq(metric_name),
        ScanIndexForward=False,
        Limit=1,
    )
    rows = result.get("Items", [])
    return rows[0] if rows else None


def _latest_month(table: Any, fallback: str) -> str:
    candidates = []
    for slug, _ in DEPARTMENTS:
        row = _query_latest_row(table, f"headcount_{slug}")
        if row:
            candidates.append(str(row["date"]))
    if candidates:
        return max(candidates)
    row = _query_latest_row(table, "funnel_received")
    return str(row["date"]) if row else fallback


def _month_param(params: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    value = params.get("month")
    if value is None or value == "":
        return None, None
    try:
        _month_index(value)
    except (TypeError, ValueError):
        return None, error("bad_request", "month must be a valid YYYY-MM calendar month", 400)
    return value, None


def _months_param(params: dict[str, Any]) -> tuple[int | None, dict[str, Any] | None]:
    raw = params.get("months", "12")
    if isinstance(raw, bool):
        return None, error("bad_request", "months must be an integer between 1 and 12", 400)
    try:
        count = int(raw)
    except (TypeError, ValueError):
        return None, error("bad_request", "months must be an integer between 1 and 12", 400)
    if str(count) != str(raw) or not 1 <= count <= 12:
        return None, error("bad_request", "months must be an integer between 1 and 12", 400)
    return count, None


def _metrics_handler(
    event: dict[str, Any],
    *,
    dynamodb: Any | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    params = event.get("queryStringParameters") or {}
    if not isinstance(params, dict):
        return error("bad_request", "Query parameters must be an object", 400)
    path = str(event.get("rawPath") or event.get("path") or "").rstrip("/")
    current = now or _utc_now()
    if current.tzinfo is None:
        raise ValueError("now must be timezone-aware")
    generated = _iso(current)
    resource = dynamodb if dynamodb is not None else boto3.resource("dynamodb")
    table = resource.Table(os.environ.get("ANALYTICS_TABLE", "wfa-dev-analytics"))

    if path.endswith("/metrics/headcount"):
        count, invalid = _months_param(params)
        if invalid:
            return invalid
        latest = _latest_month(table, current.strftime("%Y-%m"))
        end_index = _month_index(latest)
        months = [_month_key(index) for index in range(end_index - count + 1, end_index + 1)]
        start, end = months[0], months[-1]
        series: dict[str, dict[str, int]] = {}
        for slug, _ in DEPARTMENTS:
            for metric in (f"headcount_{slug}", f"hires_{slug}", f"departures_{slug}"):
                values = _query_series(table, metric, start=start, end=end)
                series[metric] = {str(row["date"]): int(row.get("value", 0)) for row in values}
        totals: dict[str, list[int]] = {}
        for metric in ("headcount_total", "hires_total", "departures_total"):
            values = _query_series(table, metric, start=start, end=end)
            by_month = {str(row["date"]): int(row.get("value", 0)) for row in values}
            totals[metric.removesuffix("_total")] = [by_month.get(key, 0) for key in months]
        departments = [{
            "slug": slug,
            "name": label,
            "headcount": [series[f"headcount_{slug}"].get(key, 0) for key in months],
            "hires": [series[f"hires_{slug}"].get(key, 0) for key in months],
            "departures": [series[f"departures_{slug}"].get(key, 0) for key in months],
        } for slug, label in DEPARTMENTS]
        return ok({"months": months, "departments": departments, "totals": totals, "generated_at": generated})

    if path.endswith("/metrics/leave"):
        selected, invalid = _month_param(params)
        if invalid:
            return invalid
        selected = selected or _latest_month(table, current.strftime("%Y-%m"))
        departments = []
        for slug, label in DEPARTMENTS:
            current_rows = _query_series(table, f"leave_util_{slug}", start=selected, end=selected)
            average_rows = _query_series(table, f"leave_util_3mo_avg_{slug}", start=selected, end=selected)
            departments.append({
                "slug": slug,
                "name": label,
                "utilisation_pct": float(current_rows[0].get("value", 0)) if current_rows else 0.0,
                "three_month_avg_pct": float(average_rows[0].get("value", 0)) if average_rows else 0.0,
            })
        return ok({"month": selected, "departments": departments, "generated_at": generated})

    if path.endswith("/metrics/funnel"):
        selected, invalid = _month_param(params)
        if invalid:
            return invalid
        selected = selected or _latest_month(table, current.strftime("%Y-%m"))
        stages = []
        previous: int | None = None
        for stage in STAGES:
            rows = _query_series(table, f"funnel_{stage}", start=selected, end=selected)
            value = int(rows[0].get("value", 0)) if rows else 0
            conversion = 100.0 if previous is None else (
                round(value * 100 / previous, 1) if previous else 0.0
            )
            stages.append({
                "stage": stage,
                "count": value,
                "conversion_from_previous_pct": conversion,
            })
            previous = value
        return ok({"month": selected, "stages": stages, "generated_at": generated})

    if path.endswith("/system/health"):
        cutoff = current - timedelta(minutes=60)
        series: dict[str, dict[str, Any]] = {}
        start = cutoff.strftime("%Y-%m-%dT%H:%MZ")
        end = current.strftime("%Y-%m-%dT%H:%MZ")
        for metric in ("sys_api_requests", "sys_api_5xx", "sys_lambda_errors"):
            rows = _query_series(table, metric, start=start, end=end)
            points = []
            for row in rows:
                try:
                    timestamp = datetime.strptime(str(row["date"]), "%Y-%m-%dT%H:%MZ").replace(tzinfo=UTC)
                except (KeyError, ValueError):
                    continue
                if cutoff <= timestamp <= current:
                    points.append({"ts": _iso(timestamp), "value": float(row.get("value", 0))})
            points.sort(key=lambda point: point["ts"])
            series[metric] = {"points": points, "total": sum(point["value"] for point in points)}
        latest_success = _query_latest_row(table, "sys_aggregator_last_success")
        if latest_success:
            epoch = int(latest_success.get("value", 0))
            last_success = datetime.fromtimestamp(epoch, UTC)
            age = (current - last_success).total_seconds()
            aggregator = {
                "status": "ok" if 0 <= age < 26 * 3600 else "stale",
                "last_success_at": _iso(last_success),
            }
        else:
            aggregator = {"status": "unknown"}
        return ok({
            "window_minutes": 60,
            "api_requests": series["sys_api_requests"],
            "api_5xx": series["sys_api_5xx"],
            "lambda_errors": series["sys_lambda_errors"],
            "aggregator": aggregator,
            "generated_at": generated,
        })
    return error("not_found", "Route not found", 404)


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    del context
    try:
        require_group(event)
    except AuthorizationError as exc:
        return error(exc.code, exc.message, exc.status_code)
    try:
        return _metrics_handler(event)
    except Exception:
        LOGGER.exception("Metrics API request failed")
        return error("internal_error", "An unexpected error occurred", 500)
