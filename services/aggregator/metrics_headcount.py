"""Monthly headcount, hire and departure metrics (pure functions)."""

from __future__ import annotations

import calendar
from collections.abc import Iterable
from datetime import date
from typing import Any

DEPARTMENTS = (
    "engineering",
    "product",
    "design",
    "sales",
    "marketing",
    "hr",
    "finance",
    "operations",
)


def month_keys(as_of: date, count: int = 12) -> list[str]:
    """Return ascending calendar month keys ending in as_of's month."""
    if count < 1:
        raise ValueError("count must be positive")
    index = as_of.year * 12 + as_of.month - 1
    return [
        f"{year:04d}-{month_index + 1:02d}"
        for offset in range(count - 1, -1, -1)
        for year, month_index in [divmod(index - offset, 12)]
    ]


def _month_bounds(month: str) -> tuple[date, date]:
    year_text, month_text = month.split("-", maxsplit=1)
    year, month_number = int(year_text), int(month_text)
    last_day = calendar.monthrange(year, month_number)[1]
    return date(year, month_number, 1), date(year, month_number, last_day)


def calculate_headcount(
    employees: Iterable[dict[str, Any]],
    months: Iterable[str],
) -> dict[str, dict[str, int]]:
    """Calculate end-of-month active headcount, hires and departures.

    A person hired and terminated in the same month contributes to both
    movement metrics but not to that month's closing headcount.
    """
    rows = list(employees)
    month_list = list(months)
    result: dict[str, dict[str, int]] = {}

    for department in (*DEPARTMENTS, "total"):
        result[f"headcount_{department}"] = {}
        result[f"hires_{department}"] = {}
        result[f"departures_{department}"] = {}

    for month in month_list:
        start, end = _month_bounds(month)
        for department in (*DEPARTMENTS, "total"):
            scoped = (
                rows
                if department == "total"
                else [row for row in rows if row["department"] == department]
            )
            closing = 0
            hires = 0
            departures = 0
            for employee in scoped:
                hire_date = date.fromisoformat(employee["hire_date"])
                termination_text = employee.get("termination_date")
                termination_date = (
                    date.fromisoformat(termination_text) if termination_text else None
                )
                if start <= hire_date <= end:
                    hires += 1
                if termination_date is not None and start <= termination_date <= end:
                    departures += 1
                if hire_date <= end and (
                    termination_date is None or termination_date > end
                ):
                    closing += 1

            result[f"headcount_{department}"][month] = closing
            result[f"hires_{department}"][month] = hires
            result[f"departures_{department}"][month] = departures

    return result
