"""Tests for monthly headcount and workforce movement metrics."""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from services.aggregator.metrics_headcount import calculate_headcount, month_keys  # noqa: E402


def test_month_keys_cross_year_boundary_and_include_as_of_month():
    assert month_keys(date(2026, 11, 27), 3) == ["2026-09", "2026-10", "2026-11"]


def test_month_keys_rejects_non_positive_count():
    import pytest

    with pytest.raises(ValueError):
        month_keys(date(2026, 11, 27), 0)


def test_closing_headcount_hires_and_departures_use_month_end_semantics():
    employees = [
        {"employee_id": "E1", "department": "engineering", "hire_date": "2026-01-01"},
        {"employee_id": "E2", "department": "engineering", "hire_date": "2026-02-28"},
        {
            "employee_id": "E3",
            "department": "engineering",
            "hire_date": "2026-02-01",
            "termination_date": "2026-02-28",
        },
        {
            "employee_id": "E4",
            "department": "sales",
            "hire_date": "2025-01-01",
            "termination_date": "2026-03-01",
        },
    ]
    result = calculate_headcount(employees, ["2026-01", "2026-02", "2026-03"])

    assert result["headcount_engineering"] == {
        "2026-01": 1,
        "2026-02": 2,
        "2026-03": 2,
    }
    assert result["hires_engineering"] == {
        "2026-01": 1,
        "2026-02": 2,
        "2026-03": 0,
    }
    assert result["departures_engineering"] == {
        "2026-01": 0,
        "2026-02": 1,
        "2026-03": 0,
    }
    assert result["headcount_sales"]["2026-02"] == 1
    assert result["headcount_sales"]["2026-03"] == 0
    assert result["departures_sales"]["2026-03"] == 1


def test_same_month_hire_and_termination_is_movement_not_closing_headcount():
    result = calculate_headcount(
        [
            {
                "employee_id": "E1",
                "department": "product",
                "hire_date": "2026-05-02",
                "termination_date": "2026-05-31",
            }
        ],
        ["2026-05"],
    )
    assert result["hires_product"]["2026-05"] == 1
    assert result["departures_product"]["2026-05"] == 1
    assert result["headcount_product"]["2026-05"] == 0


def test_all_departments_and_totals_are_present_even_when_empty():
    result = calculate_headcount([], ["2026-11"])
    assert len(result) == 27
    assert result["headcount_total"]["2026-11"] == 0
    assert result["hires_operations"]["2026-11"] == 0
    assert result["departures_finance"]["2026-11"] == 0
