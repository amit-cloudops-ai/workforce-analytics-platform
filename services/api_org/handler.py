"""Active employee organisation tree API with defensive hierarchy handling."""

from __future__ import annotations

import logging
import os
from datetime import UTC, datetime
from typing import Any

import boto3

try:
    from services.shared.auth import AuthorizationError, require_group
    from services.shared.http import error, ok
except ImportError:  # Lambda zip layout
    from shared.auth import AuthorizationError, require_group
    from shared.http import error, ok

try:  # X-Ray: patch boto3 before any client is created.
    import services.shared.tracing  # noqa: F401
except ImportError:
    import shared.tracing  # noqa: F401

LOGGER = logging.getLogger(__name__)
MAX_DEPTH = 6


def _scan_all(table: Any) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    request: dict[str, Any] = {}
    while True:
        result = table.scan(**request)
        items.extend(result.get("Items", []))
        last_key = result.get("LastEvaluatedKey")
        if not last_key:
            return items
        request["ExclusiveStartKey"] = last_key


def build_org_tree(employees: list[dict[str, Any]], max_depth: int = MAX_DEPTH) -> dict[str, Any]:
    """Return a stable single-root tree within the six-edge data-model limit."""
    if max_depth < 0:
        raise ValueError("max_depth cannot be negative")
    active = [dict(row) for row in employees if row.get("status") == "ACTIVE"]
    by_id = {str(row["employee_id"]): row for row in active if row.get("employee_id")}
    if len(by_id) != len(active):
        raise ValueError("duplicate or missing active employee_id")
    if not active:
        raise ValueError("no active employee root found")

    roots = sorted(
        (row for row in active if not row.get("manager_id")),
        key=lambda row: (str(row.get("name", "")).casefold(), str(row["employee_id"])),
    )
    if not roots:
        raise ValueError("no active employee root found")
    root = roots[0]
    root_id = str(root["employee_id"])
    warnings: list[str] = []
    if len(roots) > 1:
        warnings.append(f"Multiple roots found ({len(roots)}); selected {root_id} as root")

    parent: dict[str, str] = {}
    for row in active:
        employee_id = str(row["employee_id"])
        manager_id = row.get("manager_id")
        if not manager_id or employee_id == root_id:
            continue
        manager_id = str(manager_id)
        if manager_id not in by_id:
            warnings.append(f"Orphan {employee_id} attached to root {root_id}")
            continue
        if manager_id == employee_id:
            warnings.append(f"Self-cycle for {employee_id} broken; attached to root")
            continue
        parent[employee_id] = manager_id

    # A functional parent graph has at most one parent per node. Detach one
    # deterministic member from each cycle before building the child index.
    complete: set[str] = set()
    for start in sorted(parent):
        chain: list[str] = []
        positions: dict[str, int] = {}
        current = start
        while current in parent and current not in complete:
            if current in positions:
                cycle = chain[positions[current]:]
                detached = min(cycle)
                parent.pop(detached, None)
                warnings.append(
                    f"Cycle {' -> '.join(cycle)} broken at {detached}; attached to root"
                )
                break
            positions[current] = len(chain)
            chain.append(current)
            current = parent[current]
        complete.update(chain)

    parent.pop(root_id, None)
    children: dict[str, list[str]] = {}
    for employee_id in by_id:
        if employee_id == root_id:
            continue
        manager_id = parent.get(employee_id, root_id)
        children.setdefault(manager_id, []).append(employee_id)
    for child_ids in children.values():
        child_ids.sort(key=lambda key: (str(by_id[key].get("name", "")).casefold(), key))

    included: set[str] = set()

    def render(employee_id: str, depth: int, ancestors: frozenset[str]) -> dict[str, Any]:
        included.add(employee_id)
        row = by_id[employee_id]
        node = {
            "employee_id": employee_id,
            "name": str(row["name"]),
            "title": str(row["title"]),
            "department": str(row["department"]),
            "children": [],
        }
        descendants = children.get(employee_id, [])
        if depth >= max_depth and descendants:
            warnings.append(
                f"Depth limit {max_depth} reached at {employee_id}; "
                f"{len(descendants)} child(ren) and their descendants omitted"
            )
            return node
        for child_id in descendants:
            if child_id in ancestors:
                warnings.append(f"Cycle edge {employee_id} -> {child_id} omitted")
                continue
            node["children"].append(render(child_id, depth + 1, ancestors | {child_id}))
        return node

    tree = render(root_id, 0, frozenset({root_id}))
    # Nodes omitted by the depth limit must not be reattached at a shallower
    # location: doing so would defeat the explicit depth boundary.
    return {"root": tree, "employee_count": len(included), "warnings": warnings}


def lambda_handler(event: dict[str, Any], context: Any) -> dict[str, Any]:
    del context
    try:
        require_group(event)
    except AuthorizationError as exc:
        return error(exc.code, exc.message, exc.status_code)
    try:
        dynamodb = boto3.resource("dynamodb")
        table = dynamodb.Table(os.environ.get("EMPLOYEES_TABLE", "wfa-dev-employees"))
        result = build_org_tree(_scan_all(table))
        result["generated_at"] = (
            datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        )
        return ok(result)
    except ValueError as exc:
        LOGGER.exception("Organisation tree data integrity error")
        return error("data_integrity_error", str(exc), 500)
    except Exception:
        LOGGER.exception("Organisation API request failed")
        return error("internal_error", "An unexpected error occurred", 500)
