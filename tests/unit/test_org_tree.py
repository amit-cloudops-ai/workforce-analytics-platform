"""Organisation hierarchy unit tests."""

from __future__ import annotations

import pytest

from services.api_org.handler import build_org_tree


def employee(
    employee_id: str,
    name: str,
    manager_id: str | None = None,
    status: str = "ACTIVE",
) -> dict:
    row = {
        "employee_id": employee_id,
        "name": name,
        "title": "Engineer",
        "department": "engineering",
        "status": status,
    }
    if manager_id is not None:
        row["manager_id"] = manager_id
    return row


def flatten(node: dict) -> list[str]:
    return [
        node["employee_id"],
        *(employee_id for child in node["children"] for employee_id in flatten(child)),
    ]


def test_active_only_single_root_and_sorted_children():
    result = build_org_tree([
        employee("E3", "Charlie", "E1"),
        employee("E2", "Alice", "E1"),
        employee("E1", "Root"),
        employee("E4", "Gone", status="TERMINATED"),
    ])
    assert result["root"]["employee_id"] == "E1"
    assert [node["employee_id"] for node in result["root"]["children"]] == ["E2", "E3"]
    assert result["employee_count"] == 3
    assert "E4" not in flatten(result["root"])


def test_orphans_attach_to_root_with_warning():
    result = build_org_tree([
        employee("E1", "Root"),
        employee("E2", "Orphan", "MISSING"),
    ])
    assert "E2" in flatten(result["root"])
    assert any("Orphan E2" in warning for warning in result["warnings"])


def test_cycles_are_broken_with_warning():
    result = build_org_tree([
        employee("E1", "Root"),
        employee("E2", "Alice", "E3"),
        employee("E3", "Bob", "E2"),
    ])
    assert sorted(flatten(result["root"])) == ["E1", "E2", "E3"]
    assert any("Cycle" in warning for warning in result["warnings"])


def test_depth_limit_omits_nodes_beyond_six_edges():
    rows = [
        employee(f"E{i:02d}", f"Person {i}", None if i == 0 else f"E{i-1:02d}")
        for i in range(18)
    ]
    result = build_org_tree(rows, max_depth=6)
    included = flatten(result["root"])
    assert len(included) == 7
    assert "E06" in included
    assert "E07" not in included
    assert "E17" not in included
    assert result["employee_count"] == 7
    assert any("Depth limit 6" in warning for warning in result["warnings"])


def test_duplicate_ids_and_absent_root_fail_closed():
    with pytest.raises(ValueError, match="duplicate"):
        build_org_tree([employee("E1", "Root"), employee("E1", "Duplicate")])
    with pytest.raises(ValueError, match="no active employee root"):
        build_org_tree([employee("E2", "Orphan", "missing")])
