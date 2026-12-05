"""Tests for leave utilisation and prior-three-month averaging."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.aggregator.metrics_leave import calculate_leave_utilisation  # noqa: E402


def test_leave_utilisation_uses_month_end_active_headcount_and_one_decimal():
    employees = [
        {"employee_id": "E1", "department": "engineering", "hire_date": "2026-01-01"},
        {"employee_id": "E2", "department": "engineering", "hire_date": "2026-01-01"},
        {
            "employee_id": "E3",
            "department": "engineering",
            "hire_date": "2026-01-01",
            "termination_date": "2026-02-28",
        },
    ]
    leave = [
        {"employee_id": "E1", "leave_start": "2026-01-10", "days": 2},
        {"employee_id": "E2", "leave_start": "2026-01-20", "days": 1},
        {"employee_id": "E3", "leave_start": "2026-02-01", "days": 4},
    ]
    result = calculate_leave_utilisation(employees, leave, ["2026-01", "2026-02"])

    assert result["leave_util_engineering"]["2026-01"] == 50.0
    # E3 is not active at February month end, so denominator is two people.
    assert result["leave_util_engineering"]["2026-02"] == 100.0


def test_three_month_average_excludes_current_month_and_uses_available_history():
    employees = [
        {"employee_id": "E1", "department": "sales", "hire_date": "2026-01-01"}
    ]
    leave = [
        {"employee_id": "E1", "leave_start": "2026-01-02", "days": 1},
        {"employee_id": "E1", "leave_start": "2026-02-02", "days": 2},
        {"employee_id": "E1", "leave_start": "2026-03-02", "days": 3},
        {"employee_id": "E1", "leave_start": "2026-04-02", "days": 4},
        {"employee_id": "E1", "leave_start": "2026-05-02", "days": 5},
    ]
    result = calculate_leave_utilisation(
        employees, leave, ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05"]
    )
    assert result["leave_util_3mo_avg_sales"]["2026-01"] == 0.0
    assert result["leave_util_3mo_avg_sales"]["2026-02"] == 50.0
    assert result["leave_util_3mo_avg_sales"]["2026-03"] == 75.0
    assert result["leave_util_3mo_avg_sales"]["2026-04"] == 100.0
    assert result["leave_util_3mo_avg_sales"]["2026-05"] == 150.0


def test_zero_headcount_and_empty_department_do_not_divide_by_zero():
    result = calculate_leave_utilisation(
        [
            {
                "employee_id": "E1",
                "department": "finance",
                "hire_date": "2026-02-01",
                "termination_date": "2026-02-15",
            }
        ],
        [{"employee_id": "E1", "leave_start": "2026-02-03", "days": 2}],
        ["2026-02"],
    )
    assert result["leave_util_finance"]["2026-02"] == 0.0
    assert result["leave_util_hr"]["2026-02"] == 0.0


def test_orphan_leave_record_is_ignored_instead_of_assigned_to_wrong_department():
    result = calculate_leave_utilisation(
        [],
        [{"employee_id": "MISSING", "leave_start": "2026-01-01", "days": 5}],
        ["2026-01"],
    )
    assert result["leave_util_engineering"]["2026-01"] == 0.0
