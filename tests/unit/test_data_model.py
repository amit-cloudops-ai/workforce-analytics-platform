"""WFA-005 schema and cross-record data-model validation tests."""

from __future__ import annotations

import json
import re
from collections import defaultdict
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_DIR = ROOT / "data" / "schemas"
FIXTURE_DIR = ROOT / "data" / "fixtures"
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
SYSTEM_METRICS = {
    "sys_api_requests",
    "sys_api_5xx",
    "sys_lambda_errors",
    "sys_lambda_invocations",
    "sys_aggregator_last_success",
}
FUNNEL_METRICS = {
    "funnel_received",
    "funnel_shortlisted",
    "funnel_interviewed",
    "funnel_offered",
    "funnel_joined",
}
RISK_METRICS = {"risk_band_low", "risk_band_medium", "risk_band_high"}
REFERENCE_TIME = datetime(2026, 11, 1, tzinfo=UTC)


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as fixture_file:
        return json.load(fixture_file)


def fixture(name: str) -> list[dict[str, Any]]:
    return load_json(FIXTURE_DIR / f"{name}.json")


def validator(name: str) -> Draft202012Validator:
    schema = load_json(SCHEMA_DIR / f"{name}.schema.json")
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def validate_employee_hierarchy(employees: list[dict[str, Any]]) -> None:
    """Reject invalid roots, manager references, cycles, or terminated report managers."""
    by_id = {employee["employee_id"]: employee for employee in employees}
    if len(by_id) != len(employees):
        raise ValueError("employee_id values must be unique")

    roots = [employee for employee in employees if "manager_id" not in employee]
    if len(roots) != 1:
        raise ValueError(f"expected exactly one root, found {len(roots)}")

    for employee in employees:
        manager_id = employee.get("manager_id")
        if manager_id is not None and manager_id not in by_id:
            raise ValueError(f"unknown manager {manager_id} for {employee['employee_id']}")

    active_reports: defaultdict[str, list[str]] = defaultdict(list)
    for employee in employees:
        manager_id = employee.get("manager_id")
        if manager_id is not None and employee["status"] == "ACTIVE":
            active_reports[manager_id].append(employee["employee_id"])
    for manager_id, report_ids in active_reports.items():
        if by_id[manager_id]["status"] == "TERMINATED":
            raise ValueError(f"terminated manager {manager_id} has active reports {report_ids}")

    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(employee_id: str) -> None:
        if employee_id in visiting:
            raise ValueError(f"cycle detected at {employee_id}")
        if employee_id in visited:
            return
        visiting.add(employee_id)
        manager_id = by_id[employee_id].get("manager_id")
        if manager_id is not None and manager_id in by_id:
            visit(manager_id)
        visiting.remove(employee_id)
        visited.add(employee_id)

    for employee_id in by_id:
        visit(employee_id)

    depth_cache: dict[str, int] = {}

    def depth_of(employee_id: str) -> int:
        if employee_id in depth_cache:
            return depth_cache[employee_id]
        manager_id = by_id[employee_id].get("manager_id")
        depth = 0 if manager_id is None else depth_of(manager_id) + 1
        if depth > 6:
            raise ValueError(
                f"maximum hierarchy depth is 6; {employee_id} has depth {depth}"
            )
        depth_cache[employee_id] = depth
        return depth

    for employee_id in by_id:
        depth_of(employee_id)


def hierarchy_depths(employees: list[dict[str, Any]]) -> dict[str, int]:
    """Return each employee's manager-edge distance from the unique root.

    The root is depth 0; no employee may be more than six manager edges from it.
    """

    validate_employee_hierarchy(employees)
    children: defaultdict[str, list[str]] = defaultdict(list)
    root = next(employee["employee_id"] for employee in employees if "manager_id" not in employee)
    for employee in employees:
        if "manager_id" in employee:
            children[employee["manager_id"]].append(employee["employee_id"])

    depths = {root: 0}
    pending = [root]
    while pending:
        manager_id = pending.pop()
        for employee_id in children[manager_id]:
            depths[employee_id] = depths[manager_id] + 1
            pending.append(employee_id)
    return depths


def expected_analytics_date(metric_name: str) -> str | None:
    """Return the documented date shape for a known metric; None for unknown names."""
    if metric_name in SYSTEM_METRICS:
        return "system"
    if metric_name in FUNNEL_METRICS | RISK_METRICS | {"headcount_total", "hires_total", "departures_total"}:
        return "month"
    for prefix in ("headcount_", "hires_", "departures_", "leave_util_", "leave_util_3mo_avg_"):
        if metric_name.startswith(prefix) and metric_name[len(prefix) :] in DEPARTMENTS:
            return "month"
    return None


def validate_analytics_contract(item: dict[str, Any], reference_time: datetime) -> None:
    date_kind = expected_analytics_date(item["metric_name"])
    if date_kind is None:
        raise ValueError(f"undocumented metric name {item['metric_name']}")
    ttl = item.get("ttl")
    if date_kind == "system":
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}Z", item["date"]):
            raise ValueError("system metric date must use YYYY-MM-DDTHH:MMZ")
        datetime.strptime(item["date"], "%Y-%m-%dT%H:%MZ")
        expected_ttl = int((reference_time + timedelta(days=7)).timestamp())
        if ttl != expected_ttl:
            raise ValueError("system metric ttl must equal reference time plus seven days")
    else:
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", item["date"]):
            raise ValueError("monthly metric date must use YYYY-MM")
        if ttl is not None:
            raise ValueError("ttl is only documented for system metrics")


@pytest.mark.parametrize(
    ("table", "rows"),
    [
        ("employees", fixture("employees")),
        ("leave_records", fixture("leave_records")),
        ("recruitment_events", fixture("recruitment_events")),
        ("analytics", fixture("analytics")),
        ("attrition_risk", fixture("attrition_risk")),
    ],
)
def test_fixture_items_validate_against_table_schema(table: str, rows: list[dict[str, Any]]) -> None:
    item_validator = validator(table)
    for row in rows:
        item_validator.validate(row)


def test_employee_fixture_has_nine_baseline_records_one_orphan_and_two_cycle_records() -> None:
    employees = fixture("employees")
    assert len(employees) == 12
    assert len([employee for employee in employees if employee["employee_id"] <= "E0009"]) == 9
    assert employees[0]["employee_id"] == "E0001" and "manager_id" not in employees[0]
    assert any(employee["status"] == "TERMINATED" for employee in employees[:9])
    assert any(employee["hire_date"] >= "2026-10-01" for employee in employees[:9])
    by_id = {employee["employee_id"]: employee for employee in employees}
    assert by_id["E0010"]["manager_id"] not in by_id
    assert by_id["E0011"]["manager_id"] == "E0012"
    assert by_id["E0012"]["manager_id"] == "E0011"


def test_valid_employee_baseline_passes_hierarchy_validation() -> None:
    baseline = [employee for employee in fixture("employees") if employee["employee_id"] <= "E0009"]
    validate_employee_hierarchy(baseline)
    depths = hierarchy_depths(baseline)
    assert depths["E0001"] == 0
    assert depths["E0004"] == 2


def test_hierarchy_accepts_exactly_six_manager_edges() -> None:
    employees = [
        {
            "employee_id": f"E{index + 1:04d}",
            "name": f"Employee {index + 1}",
            "title": "Employee",
            "department": "engineering",
            "hire_date": "2020-01-01",
            "status": "ACTIVE",
            "performance_score": 3,
            **({"manager_id": f"E{index:04d}"} if index else {}),
        }
        for index in range(7)
    ]

    validate_employee_hierarchy(employees)
    depths = hierarchy_depths(employees)
    assert depths["E0001"] == 0
    assert depths["E0007"] == 6


def test_hierarchy_rejects_seven_manager_edges() -> None:
    employees = [
        {
            "employee_id": f"E{index + 1:04d}",
            "name": f"Employee {index + 1}",
            "title": "Employee",
            "department": "engineering",
            "hire_date": "2020-01-01",
            "status": "ACTIVE",
            "performance_score": 3,
            **({"manager_id": f"E{index:04d}"} if index else {}),
        }
        for index in range(8)
    ]

    with pytest.raises(ValueError, match="maximum hierarchy depth is 6"):
        validate_employee_hierarchy(employees)


def test_orphan_is_rejected_independently() -> None:
    employees = fixture("employees")
    baseline = [employee for employee in employees if employee["employee_id"] <= "E0009"]
    orphan = next(employee for employee in employees if employee["employee_id"] == "E0010")
    with pytest.raises(ValueError, match="unknown manager"):
        validate_employee_hierarchy([*baseline, orphan])


def test_two_employee_cycle_is_rejected_independently() -> None:
    employees = fixture("employees")
    baseline = [employee for employee in employees if employee["employee_id"] <= "E0009"]
    cycle = [employee for employee in employees if employee["employee_id"] in {"E0011", "E0012"}]
    with pytest.raises(ValueError, match="cycle detected"):
        validate_employee_hierarchy([*baseline, *cycle])


def test_hierarchy_rejects_no_root_multiple_roots_and_terminated_active_manager() -> None:
    baseline = [employee for employee in fixture("employees") if employee["employee_id"] <= "E0009"]
    no_root = [
        dict(employee, manager_id="E0002") if employee["employee_id"] == "E0001" else employee
        for employee in baseline
    ]
    with pytest.raises(ValueError, match="exactly one root"):
        validate_employee_hierarchy(no_root)
    multiple_roots = [dict(employee) for employee in baseline]
    multiple_roots[1].pop("manager_id")
    with pytest.raises(ValueError, match="exactly one root"):
        validate_employee_hierarchy(multiple_roots)
    terminated_manager = [dict(employee) for employee in baseline]
    terminated_manager[1]["status"] = "TERMINATED"
    with pytest.raises(ValueError, match="terminated manager"):
        validate_employee_hierarchy(terminated_manager)


def test_employee_schema_allows_documented_optional_fields_and_checks_performance_score() -> None:
    employee_validator = validator("employees")
    root = fixture("employees")[0]
    employee_validator.validate(root)
    invalid = dict(root, performance_score=6)
    assert list(employee_validator.iter_errors(invalid))
    bad_date = dict(root, hire_date="2026-02-30")
    assert list(employee_validator.iter_errors(bad_date))


def test_leave_schema_rejects_invalid_calendar_date() -> None:
    item_validator = validator("leave_records")
    item = fixture("leave_records")[0]
    assert list(item_validator.iter_errors(dict(item, leave_start="2026-04-31")))


def test_attrition_risk_references_only_active_baseline_employees() -> None:
    active_ids = {
        employee["employee_id"]
        for employee in fixture("employees")[:9]
        if employee["status"] == "ACTIVE"
    }
    risk = fixture("attrition_risk")
    assert all(item["employee_id"] in active_ids for item in risk)
    assert all(item["performance_score"] in {1, 2, 3, 4, 5} for item in risk)
    assert all(item["employee_id"] != "E0006" for item in risk)


def test_analytics_uses_documented_names_and_seven_day_ttl_at_fixed_time() -> None:
    for item in fixture("analytics"):
        validate_analytics_contract(item, REFERENCE_TIME)
    with pytest.raises(ValueError, match="undocumented metric name"):
        validate_analytics_contract(
            {"metric_name": "sys_unknown", "date": "2026-11-01T00:00Z", "ttl": 1794096000},
            REFERENCE_TIME,
        )
    monthly = dict(fixture("analytics")[0], ttl=1794096000)
    with pytest.raises(ValueError, match="only documented for system"):
        validate_analytics_contract(monthly, REFERENCE_TIME)
    system = fixture("analytics")[2]
    with pytest.raises(ValueError, match="seven days"):
        validate_analytics_contract(dict(system, ttl=system["ttl"] + 1), REFERENCE_TIME)


@pytest.mark.parametrize(
    ("table", "field"),
    [("analytics", "updated_at"), ("attrition_risk", "computed_at")],
)
def test_output_timestamps_accept_utc_and_reject_non_utc_or_missing_timezone(
    table: str, field: str
) -> None:
    item_validator = validator(table)
    item = fixture(table)[0]
    for timestamp in ("2026-11-01T00:00:00Z", "2026-11-01T00:00:00+00:00"):
        assert not list(item_validator.iter_errors(dict(item, **{field: timestamp})))
    for timestamp in (
        "2026-11-01T00:00:00+05:30",
        "2026-11-01T00:00:00-04:00",
        "2026-11-01T00:00:00",
        "not-a-timestamp",
    ):
        assert list(item_validator.iter_errors(dict(item, **{field: timestamp})))


def test_attrition_schema_rejects_non_integer_performance_input() -> None:
    item_validator = validator("attrition_risk")
    item = fixture("attrition_risk")[0]
    assert list(item_validator.iter_errors(dict(item, performance_score=3.5)))
