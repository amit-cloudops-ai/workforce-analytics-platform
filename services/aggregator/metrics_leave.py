"""Monthly leave utilisation and trailing three-month averages."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

try:
    from .metrics_headcount import DEPARTMENTS
except ImportError:  # Lambda zip places function modules at the archive root.
    from metrics_headcount import DEPARTMENTS


def _one_decimal(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def calculate_leave_utilisation(
    employees: Iterable[dict[str, Any]],
    leave_records: Iterable[dict[str, Any]],
    months: Iterable[str],
) -> dict[str, dict[str, float]]:
    """Return leave utilisation and the prior-three-month average by department.

    The average uses the available preceding months in the supplied ordered
    window; the first month has no prior observations and is reported as 0.0.
    """
    employee_rows = list(employees)
    employee_by_id = {row["employee_id"]: row for row in employee_rows}
    leave_by_department_month: dict[str, dict[str, int]] = defaultdict(
        lambda: defaultdict(int)
    )
    for record in leave_records:
        employee = employee_by_id.get(record["employee_id"])
        if employee is None:
            continue
        month = record["leave_start"][:7]
        leave_by_department_month[employee["department"]][month] += int(record["days"])

    month_list = list(months)
    output: dict[str, dict[str, float]] = {}
    for department in DEPARTMENTS:
        metric = f"leave_util_{department}"
        average_metric = f"leave_util_3mo_avg_{department}"
        output[metric] = {}
        output[average_metric] = {}

        for index, month in enumerate(month_list):
            active_headcount = sum(
                1
                for employee in employee_rows
                if employee["department"] == department
                and employee["hire_date"] <= _month_end(month)
                and (
                    not employee.get("termination_date")
                    or employee["termination_date"] > _month_end(month)
                )
            )
            days_taken = leave_by_department_month[department].get(month, 0)
            if active_headcount == 0:
                utilisation = 0.0
            else:
                raw = (
                    Decimal(days_taken)
                    / Decimal(active_headcount * 2)
                    * Decimal(100)
                )
                utilisation = _one_decimal(raw)
            output[metric][month] = utilisation

            prior_months = month_list[max(0, index - 3) : index]
            if prior_months:
                mean = sum(
                    Decimal(str(output[metric][prior])) for prior in prior_months
                ) / Decimal(len(prior_months))
                output[average_metric][month] = _one_decimal(mean)
            else:
                output[average_metric][month] = 0.0

    return output


def _month_end(month: str) -> str:
    year_text, month_text = month.split("-", maxsplit=1)
    year, month_number = int(year_text), int(month_text)
    from calendar import monthrange

    return date(year, month_number, monthrange(year, month_number)[1]).isoformat()
