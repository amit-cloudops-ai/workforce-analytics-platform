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
except ImportError:  # Lambda packaging places services' contents at zip root.
    from shared.auth import AuthorizationError, require_group
    from shared.http import error, ok

LOGGER = logging.getLogger(__name__)
DEPARTMENTS = (
    ("engineering", "Engineering"), ("product", "Product"),
    ("design", "Design"), ("sales", "Sales"),
    ("marketing", "Marketing"), ("hr", "HR"),
    ("finance", "Finance"), ("operations", "Operations"),
)
STAGES = ("received", "shortlisted", "interviewed", "offered", "joined")
MONTH_RE = re.compile(r"^\\d{4}-(?:0[1-9]|1[0-2])$")


def _utc_now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _query_all(table: Any, metric_name: str, *, descending: bool = False) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    request: dict[str, Any] = {
        "KeyConditionExpression": Key("metric_name").eq(metric_name),
        "ScanIndexForward": not descending,
    }
    while True:
        result = table.query(**request)
        rows.extend(result.get("Items", []))
        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            return rows
        request["ExclusiveStartKey"] = last_key


def _latest_month(table: Any) -> str:
    months: list[str] = []
    for slug, _ in DEPARTMENTS:
        rows = _query_all(table, f"headcount_{slug}", descending=True)
        if rows:
            months.append(str(rows[-1]["date"]))
    if months:
        return max(months)
    rows = _query_all(table, "funnel_received", descending=True)
    return str(rows[-1]["date"]) if rows else datetime.now(UTC).strftime("%Y-%m")


def _month_param(params: dict[str, Any]) -> tuple[str | None, dict[str, Any] | None]:
    value = params.get("month")
    if value is None or value == "":
        return None, None
    if not isinstance(value, str) or MONTH_RE.fullmatch(value) is None:
        return None, error("bad_request", "month must be a valid YYYY-MM calendar month", 400)
    return value, None


def _metrics_handler(
    event: dict[str, Any], *, dynamodb: Any | None = None, now: datetime | None = None
) -> dict[str, Any]:
    params = event.get("queryStringParameters") or {}
    if not isinstance(params, dict):
        params = {}
    path = str(event.get("rawPath") or event.get("path") or "").rstrip("/")
    resource = dynamodb if dynamodb is not None else boto3.resource("dynamodb")
    table = resource.Table(os.environ.get("ANALYTICS_TABLE", "wfa-dev-analytics"))
    current = now or _utc_now()
    generated = _iso(current)

    if path.endswith("/metrics/headcount"):
        raw_count = params.get("months", "12")
        try:
            count = int(raw_count)
        except (TypeError, ValueError):
            return error("bad_request", "months must be an integer between 1 and 12", 400)
        if str(count) != str(raw_count) or not 1 <= count <= 12:
            return error("bad_request", "months must be an integer between 1 and 12", 400)
        latest = _latest_month(table)
        year, month = (int(part) for part in latest.split("-"))
        end_index = year * 12 + month - 1
        months = [
            f"{(end_index - offset) // 12:04d}-{((end_index - offset) % 12) + 1:02d}"
            for offset in range(count - 1, -1, -1)
        ]
        series: dict[str, dict[str, int]] = {}
        for slug, _ in DEPARTMENTS:
            for metric in (f"headcount_{slug}", f"hires_{slug}", f"departures_{slug}"):
                series[metric] = {
                    str(row["date"]): int(row.get("value", 0))
                    for row in _query_all(table, metric)
                }
        totals = {}
        for metric in ("headcount_total", "hires_total", "departures_total"):
            values = {str(row["date"]): int(row.get("value", 0)) for row in _query_all(table, metric)}
            totals[metric.removesuffix("_total")] = [values.get(month_key, 0) for month_key in months]
        departments = []
        for slug, label in DEPARTMENTS:
            departments.append({
                "slug": slug, "name": label,
                "headcount": [series[f"headcount_{slug}"].get(month_key, 0) for month_key in months],
                "hires": [series[f"hires_{slug}"].get(month_key, 0) for month_key in months],
                "departures": [series[f"departures_{slug}"].get(month_key, 0) for month_key in months],
            })
        return ok({"months": months, "departments": departments, "totals": totals, "generated_at": generated})

    if path.endswith("/metrics/leave"):
        selected, invalid = _month_param(params)
        if invalid:
            return invalid
        selected = selected or _latest_month(table)
        departments = []
        for slug, label in DEPARTMENTS:
            current_rows = _query_all(table, f"leave_util_{slug}")
            average_rows = _query_all(table, f"leave_util_3mo_avg_{slug}")
            current_values = {str(row["date"]): float(row.get("value", 0)) for row in current_rows}
            average_values = {str(row["date"]): float(row.get("value", 0)) for row in average_rows}
            departments.append({
                "slug": slug, "name": label,
                "utilisation_pct": current_values.get(selected, 0.0),
                "three_month_avg_pct": average_values.get(selected, 0.0),
            })
        return ok({"month": selected, "departments": departments, "generated_at": generated})

    if path.endswith("/metrics/funnel"):
        selected, invalid = _month_param(params)
        if invalid:
            return invalid
        selected = selected or _latest_month(table)
        stages = []
        previous: int | None = None
        for stage in STAGES:
            rows = _query_all(table, f"funnel_{stage}")
            value = next((int(row.get("value", 0)) for row in rows if row.get("date") == selected), 0)
            conversion = 100.0 if previous is None else (round(value * 100 / previous, 1) if previous else 0.0)
            stages.append({"stage": stage, "count": value, "conversion_from_previous_pct": conversion})
            previous = value
        return ok({"month": selected, "stages": stages, "generated_at": generated})

    if path.endswith("/system/health"):
        cutoff = current - timedelta(minutes=60)
        series: dict[str, dict[str, Any]] = {}
        for metric in ("sys_api_requests", "sys_api_5xx", "sys_lambda_errors"):
            rows = _query_all(table, metric)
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
        success_rows = _query_all(table, "sys_aggregator_last_success", descending=True)
        if success_rows:
            last_epoch = int(success_rows[-1].get("value", 0))
            last_success = datetime.fromtimestamp(last_epoch, UTC)
            age = (current - last_success).total_seconds()
            aggregator = {"status": "ok" if 0 <= age < 26 * 3600 else "stale", "last_success_at": _iso(last_success)}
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
    """API Gateway Lambda entrypoint with group check and safe error handling."""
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
