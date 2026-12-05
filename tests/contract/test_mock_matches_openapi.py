"""Validate every checked-in frontend mock against the OpenAPI 200-response schema."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft7Validator, RefResolver
from openapi_spec_validator import validate

ROOT = Path(__file__).resolve().parents[2]
OPENAPI_PATH = ROOT / "docs" / "openapi.yaml"
MOCK_DIR = ROOT / "frontend" / "mock"
MOCKS = {
    "/metrics/headcount": "metrics-headcount.json",
    "/metrics/leave": "metrics-leave.json",
    "/metrics/funnel": "metrics-funnel.json",
    "/attrition/top10": "attrition-top10.json",
    "/org/tree": "org-tree.json",
    "/system/health": "system-health.json",
}


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def test_every_openapi_endpoint_has_exactly_one_mock() -> None:
    with OPENAPI_PATH.open(encoding="utf-8") as source:
        spec = yaml.safe_load(source)

    get_paths = {
        path for path, path_item in spec["paths"].items() if "get" in path_item
    }
    assert get_paths == set(MOCKS)
    assert len(MOCKS) == 6


def test_mock_responses_validate_against_openapi() -> None:
    with OPENAPI_PATH.open(encoding="utf-8") as source:
        spec = yaml.safe_load(source)

    validate(spec)
    resolver = RefResolver.from_schema(spec)

    for endpoint, filename in MOCKS.items():
        operation = spec["paths"][endpoint]["get"]
        response_schema = operation["responses"]["200"]["content"][
            "application/json"
        ]["schema"]
        payload = load_json(MOCK_DIR / filename)
        validator = Draft7Validator(response_schema, resolver=resolver)
        errors = sorted(
            validator.iter_errors(payload),
            key=lambda error: list(error.absolute_path),
        )
        assert not errors, (
            f"{filename} does not match {endpoint}: "
            + "; ".join(error.message for error in errors)
        )

def test_orphan_is_attached_to_root_and_counted() -> None:
    payload = load_json(MOCK_DIR / "org-tree.json")
    root = payload["root"]
    orphan = next(
        (employee for employee in root["children"] if employee["employee_id"] == "E0099"),
        None,
    )

    assert orphan is not None
    assert payload["employee_count"] == 9
    assert any("E0099" in warning and "attached to the root" in warning for warning in payload["warnings"])


def rounded_one_decimal(value: Decimal) -> Decimal:
    return value.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP)


def test_leave_utilisation_mocks_are_derivable_from_whole_days() -> None:
    headcount = load_json(MOCK_DIR / "metrics-headcount.json")
    leave = load_json(MOCK_DIR / "metrics-leave.json")
    latest_headcount = {
        row["slug"]: row["headcount"][-1] for row in headcount["departments"]
    }
    prior_month_indices = [
        headcount["months"].index(month)
        for month in ("2026-08", "2026-09", "2026-10")
    ]
    prior_headcount = {
        row["slug"]: [row["headcount"][index] for index in prior_month_indices]
        for row in headcount["departments"]
    }
    november_days = {
        "engineering": 38,
        "product": 10,
        "design": 8,
        "sales": 22,
        "marketing": 9,
        "hr": 5,
        "finance": 8,
        "operations": 10,
    }
    three_month_days = {
        "engineering": (34, 35, 37),
        "product": (9, 9, 10),
        "design": (7, 7, 8),
        "sales": (20, 20, 20),
        "marketing": (8, 10, 10),
        "hr": (5, 5, 6),
        "finance": (7, 7, 8),
        "operations": (9, 9, 10),
    }

    for row in leave["departments"]:
        denominator = Decimal(latest_headcount[row["slug"]] * 2)
        current_pct = rounded_one_decimal(
            Decimal(november_days[row["slug"]] * 100) / denominator
        )
        monthly_pcts = [
            rounded_one_decimal(
                Decimal(days * 100) / Decimal(monthly_headcount * 2)
            )
            for days, monthly_headcount in zip(
                three_month_days[row["slug"]],
                prior_headcount[row["slug"]],
                strict=True,
            )
        ]
        average_pct = rounded_one_decimal(sum(monthly_pcts) / Decimal(3))
        assert current_pct == Decimal(str(row["utilisation_pct"]))
        assert average_pct == Decimal(str(row["three_month_avg_pct"]))


def test_attrition_mock_matches_scoring_formula_and_ranking() -> None:
    payload = load_json(MOCK_DIR / "attrition-top10.json")
    tenure_points = [
        (0, 6, 70),
        (6, 12, 90),
        (12, 24, 70),
        (24, 36, 50),
        (36, 60, 30),
        (60, 10**9, 20),
    ]
    expected_order = sorted(
        payload["employees"],
        key=lambda employee: (-employee["risk_score"], employee["employee_id"]),
    )
    assert [employee["employee_id"] for employee in payload["employees"]] == [
        employee["employee_id"] for employee in expected_order
    ]

    for rank, employee in enumerate(payload["employees"], start=1):
        assert employee["rank"] == rank
        factors = {factor["factor"]: factor for factor in employee["factors"]}
        performance = factors["performance"]["input"]["performance_score"]
        leave = factors["leave"]["input"]
        tenure = factors["tenure"]["input"]["tenure_months"]
        quota = Decimal(24 * min(max(tenure, 1), 12)) / Decimal(12)
        assert Decimal(str(leave["quota_12m"])) == quota

        tenure_component = next(
            points for lower, upper, points in tenure_points if lower <= tenure < upper
        )
        performance_component = Decimal(5 - performance) / Decimal(4) * Decimal(100)
        leave_component = min(
            Decimal(leave["leave_days_12m"]) / quota, Decimal(1)
        ) * Decimal(100)
        expected_points = {
            "performance": performance_component * Decimal("0.40"),
            "leave": leave_component * Decimal("0.35"),
            "tenure": Decimal(tenure_component) * Decimal("0.25"),
        }
        for name, points in expected_points.items():
            assert Decimal(str(factors[name]["weighted_points"])) == rounded_one_decimal(
                points
            )
        expected_score = rounded_one_decimal(sum(expected_points.values()))
        assert Decimal(str(employee["risk_score"])) == expected_score
        expected_band = (
            "high" if expected_score >= 65 else "medium" if expected_score >= 40 else "low"
        )
        assert employee["band"] == expected_band


def test_shared_employee_details_match_across_mocks() -> None:
    tree = load_json(MOCK_DIR / "org-tree.json")
    attrition = load_json(MOCK_DIR / "attrition-top10.json")
    tree_by_id = {
        employee["employee_id"]: employee for employee in walk_employees(tree["root"])
    }

    for employee in attrition["employees"]:
        tree_employee = tree_by_id.get(employee["employee_id"])
        if tree_employee is not None:
            assert tree_employee["name"] == employee["name"]
            assert tree_employee["title"] == employee["title"]
            assert tree_employee["department"] == employee["department"]

    assert tree_by_id["E0021"]["title"] == "Platform Engineer"
    assert tree_by_id["E0007"]["name"] == "Gray Wilson"
    assert "E0073" not in tree_by_id


def walk_employees(node: dict[str, Any]) -> list[dict[str, Any]]:
    employees = [node]
    for child in node.get("children", []):
        employees.extend(walk_employees(child))
    return employees


def test_health_mock_uses_fifteen_minute_snapshot_cadence() -> None:
    health = load_json(MOCK_DIR / "system-health.json")
    generated_at = datetime.fromisoformat(health["generated_at"].replace("Z", "+00:00"))
    expected_start = generated_at - timedelta(minutes=health["window_minutes"])

    for metric_name in ("api_requests", "api_5xx", "lambda_errors"):
        metric = health[metric_name]
        points = metric["points"]
        timestamps = [
            datetime.fromisoformat(point["ts"].replace("Z", "+00:00"))
            for point in points
        ]
        assert timestamps[0] == expected_start
        assert timestamps[-1] == generated_at
        assert len(points) == 5
        assert all(
            right - left == timedelta(minutes=15)
            for left, right in zip(timestamps, timestamps[1:], strict=False)
        )
        assert metric["total"] == sum(point["value"] for point in points)

def test_headcount_hires_and_departures_reconcile() -> None:
    payload = load_json(MOCK_DIR / "metrics-headcount.json")
    months = payload["months"]
    departments = payload["departments"]
    totals = payload["totals"]
    assert len(months) == 12

    for department in departments:
        previous = (
            department["headcount"][0]
            - department["hires"][0]
            + department["departures"][0]
        )
        for index in range(len(months)):
            expected = previous + department["hires"][index] - department["departures"][index]
            assert department["headcount"][index] == expected
            previous = department["headcount"][index]

    for metric in ("headcount", "hires", "departures"):
        for index in range(len(months)):
            assert totals[metric][index] == sum(
                department[metric][index] for department in departments
            )

    assert totals["headcount"][-1] == 80
    assert sum(totals["hires"]) == 13
    assert sum(totals["departures"]) == 14
