"""Deterministic attrition risk scoring, following docs/04-scoring.md."""

from __future__ import annotations

import calendar
from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

WEIGHTS = {
    "performance": Decimal("0.40"),
    "leave": Decimal("0.35"),
    "tenure": Decimal("0.25"),
}
TENURE_BANDS = (
    (6, Decimal(70)),
    (12, Decimal(90)),
    (24, Decimal(70)),
    (36, Decimal(50)),
    (60, Decimal(30)),
    (None, Decimal(20)),
)


def _round_one(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def whole_months_between(start: date, end: date) -> int:
    """Return completed calendar months between two dates."""
    if end < start:
        raise ValueError("as_of must not precede hire_date")
    months = (end.year - start.year) * 12 + end.month - start.month
    if end.day < min(start.day, calendar.monthrange(end.year, end.month)[1]):
        months -= 1
    return months


def tenure_component(tenure_months: int) -> Decimal:
    if tenure_months < 0:
        raise ValueError("tenure_months cannot be negative")
    for upper_bound, points in TENURE_BANDS:
        if upper_bound is None or tenure_months < upper_bound:
            return points
    raise AssertionError("unreachable tenure band")


def risk_band(score: Decimal | float | int) -> str:
    value = Decimal(str(score))
    if value < Decimal("40.0"):
        return "low"
    if value < Decimal("65.0"):
        return "medium"
    return "high"


def _twelve_month_cutoff(as_of: date) -> date:
    try:
        return as_of.replace(year=as_of.year - 1)
    except ValueError:
        return as_of.replace(year=as_of.year - 1, day=28)


def score_employee(
    employee: dict[str, Any],
    leave_records: Iterable[dict[str, Any]],
    as_of: date,
) -> dict[str, Any]:
    """Score one active employee and expose raw inputs plus weighted factors."""
    if employee.get("status") != "ACTIVE":
        raise ValueError("attrition risk is calculated for ACTIVE employees only")

    hire_date = date.fromisoformat(employee["hire_date"])
    tenure_months = whole_months_between(hire_date, as_of)
    cutoff = _twelve_month_cutoff(as_of)
    leave_days = sum(
        int(record["days"])
        for record in leave_records
        if record["employee_id"] == employee["employee_id"]
        and cutoff <= date.fromisoformat(record["leave_start"]) <= as_of
    )

    performance_score = int(employee["performance_score"])
    if not 1 <= performance_score <= 5:
        raise ValueError("performance_score must be between 1 and 5")

    performance_component = (
        Decimal(5 - performance_score) / Decimal(4) * Decimal(100)
    )
    quota_months = min(max(tenure_months, 1), 12)
    quota_12m = Decimal(24) * Decimal(quota_months) / Decimal(12)
    leave_component = min(Decimal(leave_days) / quota_12m, Decimal(1)) * Decimal(100)
    tenure_points_raw = tenure_component(tenure_months)

    performance_points = _round_one(WEIGHTS["performance"] * performance_component)
    leave_points = _round_one(WEIGHTS["leave"] * leave_component)
    tenure_points = _round_one(WEIGHTS["tenure"] * tenure_points_raw)
    total = _round_one(
        WEIGHTS["performance"] * performance_component
        + WEIGHTS["leave"] * leave_component
        + WEIGHTS["tenure"] * tenure_points_raw
    )

    return {
        "employee_id": employee["employee_id"],
        "name": employee["name"],
        "department": employee["department"],
        "title": employee["title"],
        "risk_score": float(total),
        "band": risk_band(total),
        "performance_points": float(performance_points),
        "leave_points": float(leave_points),
        "tenure_points": float(tenure_points),
        "performance_score": performance_score,
        "leave_days_12m": leave_days,
        "tenure_months": tenure_months,
    }


def score_active_employees(
    employees: Iterable[dict[str, Any]],
    leave_records: Iterable[dict[str, Any]],
    as_of: date,
) -> list[dict[str, Any]]:
    """Score active employees and rank by score descending, then ID ascending."""
    leave_rows = list(leave_records)
    scored = [
        score_employee(employee, leave_rows, as_of)
        for employee in employees
        if employee.get("status") == "ACTIVE"
    ]
    return sorted(scored, key=lambda row: (-row["risk_score"], row["employee_id"]))
