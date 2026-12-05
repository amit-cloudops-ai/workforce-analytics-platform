"""Boundary and worked-example tests for attrition risk scoring."""

from datetime import date

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.aggregator.risk import (
    risk_band,
    score_active_employees,
    score_employee,
    tenure_component,
    whole_months_between,
)  # noqa: E402


def employee(**overrides):
    row = {
        "employee_id": "E0001",
        "name": "Test Employee",
        "department": "engineering",
        "title": "Engineer",
        "hire_date": "2026-03-27",
        "status": "ACTIVE",
        "performance_score": 2,
    }
    return {**row, **overrides}


def test_documented_worked_example_is_reproduced():
    row = employee(hire_date="2026-03-27")
    leave = [{"employee_id": "E0001", "leave_start": "2026-11-01", "days": 20}]
    result = score_employee(row, leave, date(2026, 11, 27))
    assert result["risk_score"] == 87.5
    assert result["band"] == "high"
    assert result["performance_points"] == 30.0
    assert result["leave_points"] == 35.0
    assert result["tenure_points"] == 22.5
    assert result["tenure_months"] == 8


@pytest.mark.parametrize(
    ("months", "expected"),
    [(0, 70), (5, 70), (6, 90), (11, 90), (12, 70), (23, 70),
     (24, 50), (35, 50), (36, 30), (59, 30), (60, 20), (120, 20)],
)
def test_tenure_lookup_boundaries(months, expected):
    assert tenure_component(months) == expected


@pytest.mark.parametrize(
    ("score", "expected"),
    [(39.9, "low"), (40.0, "medium"), (64.9, "medium"), (65.0, "high")],
)
def test_risk_band_thresholds(score, expected):
    assert risk_band(score) == expected


def test_new_joiner_leave_quota_is_prorated_to_one_month_minimum():
    result = score_employee(
        employee(hire_date="2026-11-20"),
        [{"employee_id": "E0001", "leave_start": "2026-11-25", "days": 2}],
        date(2026, 11, 27),
    )
    assert result["tenure_months"] == 0
    assert result["leave_days_12m"] == 2
    assert result["leave_points"] == 35.0


def test_leave_window_includes_cutoff_and_as_of_but_excludes_outside_dates():
    leave = [
        {"employee_id": "E0001", "leave_start": "2025-11-27", "days": 1},
        {"employee_id": "E0001", "leave_start": "2025-11-26", "days": 9},
        {"employee_id": "E0001", "leave_start": "2026-11-27", "days": 1},
        {"employee_id": "E0001", "leave_start": "2026-11-28", "days": 9},
    ]
    result = score_employee(employee(), leave, date(2026, 11, 27))
    assert result["leave_days_12m"] == 2


def test_whole_months_uses_completed_months_and_rejects_future_hire():
    assert whole_months_between(date(2025, 1, 31), date(2025, 2, 27)) == 0
    assert whole_months_between(date(2025, 1, 31), date(2025, 2, 28)) == 1
    with pytest.raises(ValueError):
        whole_months_between(date(2026, 1, 1), date(2025, 12, 31))


def test_only_active_employees_are_scored_and_ties_use_employee_id():
    employees = [
        employee(employee_id="E0002"),
        employee(employee_id="E0001"),
        employee(employee_id="E0003", status="TERMINATED"),
    ]
    result = score_active_employees(employees, [], date(2026, 11, 27))
    assert [row["employee_id"] for row in result] == ["E0001", "E0002"]
