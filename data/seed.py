"""Generate a deterministic, synthetic workforce dataset.

This module never creates a boto3 session or discovers AWS credentials. The CLI
only generates and reports a local dataset. Tests may pass moto-backed table
objects to write_dataset() to verify DynamoDB serialization and idempotency.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import random
import time
from collections import Counter
from datetime import date, timedelta
from typing import Any

from boto3.dynamodb.table import BatchWriter
from botocore.exceptions import ClientError

REFERENCE_DATE = date(2026, 11, 27)
RANDOM_SEED = 42
DEPARTMENTS = {
    "engineering": 26,
    "product": 8,
    "design": 6,
    "sales": 14,
    "marketing": 8,
    "hr": 5,
    "finance": 6,
    "operations": 7,
}
FIRST_NAMES = (
    "Alex", "Bailey", "Casey", "Drew", "Emery", "Finley", "Gray", "Harper",
    "Indigo", "Jules", "Kai", "Logan", "Morgan", "Noah", "Oakley", "Parker",
    "Quinn", "Riley", "Sage", "Taylor", "Uma", "Val", "Winter", "Xander",
    "Yael", "Zion", "Avery", "Blake", "Cameron", "Dakota", "Elliot",
    "Frankie", "Gale", "Hayden", "Ira", "Jordan", "Kendall", "Lane", "Micah",
    "Nico", "Orion", "Peyton", "Reese", "Skyler", "Tatum", "Ari", "Devon",
    "Ellis",
)
LAST_NAMES = (
    "Morgan", "Chen", "Patel", "Kim", "Singh", "Rao", "Wilson", "Das",
    "Brown", "Park", "Lewis", "Ahmed", "Shah", "Nair", "Mehta", "Iyer",
    "Khan", "Joshi", "Gupta", "Kapoor", "Menon", "Reddy", "Bose", "Dutta",
    "Kulkarni", "Pillai", "Sharma", "Verma", "Thomas", "Fernandes",
)
LEAD_TITLES = {
    "engineering": "Engineering Manager",
    "product": "Product Manager",
    "design": "Design Lead",
    "sales": "Sales Manager",
    "marketing": "Marketing Manager",
    "hr": "HR Manager",
    "finance": "Finance Manager",
}
TITLES = {
    "engineering": ("Engineer", "Senior Engineer", "Data Engineer"),
    "product": ("Product Analyst", "Product Designer"),
    "design": ("Product Designer", "UX Designer"),
    "sales": ("Account Executive", "Sales Specialist"),
    "marketing": ("Marketing Specialist", "Content Strategist"),
    "hr": ("HR Analyst", "Recruiter"),
    "finance": ("Finance Analyst",),
    "operations": ("Operations Analyst", "Operations Manager"),
}
RECRUITMENT_STAGES = (
    ("received",) * 11
    + ("shortlisted",) * 6
    + ("interviewed",) * 4
    + ("offered",) * 3
    + ("joined",)
)
TABLE_KEYS = {
    "employees": ("employee_id",),
    "leave_records": ("employee_id", "leave_start"),
    "recruitment_events": ("month", "candidate_id"),
}


def _month_keys(as_of: date) -> list[str]:
    """Return the 12 calendar months ending in as_of's month."""
    final_index = as_of.year * 12 + as_of.month - 1
    months = []
    for offset in range(11, -1, -1):
        year, month_index = divmod(final_index - offset, 12)
        months.append(f"{year:04d}-{month_index + 1:02d}")
    return months


def generate_dataset(as_of: date = REFERENCE_DATE) -> dict[str, list[dict[str, Any]]]:
    """Build the same 80-active/14-terminated dataset for the same inputs."""
    rng = random.Random(RANDOM_SEED)
    name_pool = [(first, last) for first in FIRST_NAMES for last in LAST_NAMES]
    rng.shuffle(name_pool)

    employees: list[dict[str, Any]] = []
    department_managers = {"operations": "E0001"}
    next_employee_number = 2
    hire_start = date(2017, 1, 1)
    root_hire_date = hire_start + timedelta(
        days=rng.randint(0, (as_of - hire_start).days)
    )
    employees.append(
        {
            "employee_id": "E0001",
            "name": " ".join(name_pool[0]),
            "title": "Chief Executive Officer",
            "department": "operations",
            "hire_date": root_hire_date.isoformat(),
            "status": "ACTIVE",
            "performance_score": rng.randint(1, 5),
        }
    )

    for department, active_count in DEPARTMENTS.items():
        first_position = 1 if department == "operations" else 0
        for position in range(first_position, active_count):
            employee_id = f"E{next_employee_number:04d}"
            name = " ".join(name_pool[next_employee_number - 1])
            if position == 0 and department != "operations":
                title = LEAD_TITLES[department]
                manager_id = "E0001"
                department_managers[department] = employee_id
            else:
                title = rng.choice(TITLES[department])
                manager_id = department_managers.get(department, "E0001")

            hire_date = hire_start + timedelta(
                days=rng.randint(0, (as_of - hire_start).days)
            )
            if position > 0 and rng.random() < 0.18:
                hire_date = as_of - timedelta(days=rng.randint(1, 330))

            employees.append(
                {
                    "employee_id": employee_id,
                    "name": name,
                    "title": title,
                    "department": department,
                    "manager_id": manager_id,
                    "hire_date": hire_date.isoformat(),
                    "status": "ACTIVE",
                    "performance_score": rng.randint(1, 5),
                }
            )
            next_employee_number += 1

    employees.sort(key=lambda item: item["employee_id"])

    terminated_start = date(2016, 1, 1)
    department_names = list(DEPARTMENTS)
    for index in range(14):
        employee_id = f"E{next_employee_number:04d}"
        department = department_names[index % len(department_names)]
        manager_id = department_managers.get(department, "E0001")
        hire_date = terminated_start + timedelta(days=rng.randint(0, 1800))
        termination_date = as_of - timedelta(days=rng.randint(1, 364))
        employees.append(
            {
                "employee_id": employee_id,
                "name": " ".join(name_pool[next_employee_number - 1]),
                "title": rng.choice(TITLES.get(department, ("Operations Analyst",))),
                "department": department,
                "manager_id": manager_id,
                "hire_date": hire_date.isoformat(),
                "termination_date": termination_date.isoformat(),
                "status": "TERMINATED",
                "performance_score": rng.randint(1, 5),
            }
        )
        next_employee_number += 1

    employees.sort(key=lambda item: item["employee_id"])

    leave_records: list[dict[str, Any]] = []
    leave_window_start = as_of - timedelta(days=364)
    for employee in employees:
        # Leave can only occur after the employee joins and no later than
        # their termination date. This prevents impossible post-exit records.
        earliest_leave_date = max(
            leave_window_start, date.fromisoformat(employee["hire_date"])
        )
        latest_leave_date = (
            date.fromisoformat(employee["termination_date"])
            if employee["status"] == "TERMINATED"
            else as_of
        )
        if earliest_leave_date > latest_leave_date:
            continue

        for _ in range(rng.randint(0, 3)):
            leave_start = earliest_leave_date + timedelta(
                days=rng.randint(0, (latest_leave_date - earliest_leave_date).days)
            )
            days = min(
                rng.randint(1, 5),
                calendar.monthrange(leave_start.year, leave_start.month)[1]
                - leave_start.day
                + 1,
                (latest_leave_date - leave_start).days + 1,
            )
            leave_records.append(
                {
                    "employee_id": employee["employee_id"],
                    "leave_start": leave_start.isoformat(),
                    "days": days,
                    "type": rng.choice(("annual", "sick", "casual")),
                }
            )
    leave_records.sort(key=lambda item: (item["employee_id"], item["leave_start"]))

    recruitment_events: list[dict[str, Any]] = []
    department_names = list(DEPARTMENTS)
    for month in _month_keys(as_of):
        for _ in range(25):
            recruitment_events.append(
                {
                    "month": month,
                    "candidate_id": f"C{len(recruitment_events) + 1:05d}",
                    "department": rng.choice(department_names),
                    "stage_reached": rng.choice(RECRUITMENT_STAGES),
                }
            )
    recruitment_events.sort(key=lambda item: (item["month"], item["candidate_id"]))

    dataset = {
        "employees": employees,
        "leave_records": leave_records,
        "recruitment_events": recruitment_events,
    }
    validate_dataset(dataset, as_of=as_of)
    return dataset


def validate_dataset(
    dataset: dict[str, list[dict[str, Any]]], as_of: date = REFERENCE_DATE
) -> None:
    """Raise ValueError when a generated dataset violates the data contract."""
    employees = dataset["employees"]
    employee_by_id = {item["employee_id"]: item for item in employees}
    if len(employee_by_id) != len(employees):
        raise ValueError("employee_id values must be unique")

    active = [item for item in employees if item["status"] == "ACTIVE"]
    terminated = [item for item in employees if item["status"] == "TERMINATED"]
    if len(active) != 80 or len(terminated) != 14:
        raise ValueError("dataset must contain 80 active and 14 terminated employees")

    actual_distribution = Counter(item["department"] for item in active)
    if actual_distribution != Counter(DEPARTMENTS):
        raise ValueError("active employee department distribution does not match contract")

    roots = [item for item in employees if "manager_id" not in item]
    if len(roots) != 1:
        raise ValueError("employee hierarchy must contain exactly one root")

    active_reports: dict[str, int] = Counter(
        item["manager_id"] for item in active if "manager_id" in item
    )
    for employee in employees:
        if employee["hire_date"] > as_of.isoformat():
            raise ValueError(f"{employee['employee_id']} has a future hire_date")
        manager_id = employee.get("manager_id")
        if manager_id and manager_id not in employee_by_id:
            raise ValueError(f"{employee['employee_id']} has an unknown manager")
        if employee["status"] == "TERMINATED" and active_reports.get(
            employee["employee_id"], 0
        ):
            raise ValueError("a terminated employee cannot manage active employees")

        seen = {employee["employee_id"]}
        current = employee
        depth = 0
        while current.get("manager_id"):
            manager_id = current["manager_id"]
            if manager_id in seen:
                raise ValueError("employee hierarchy contains a cycle")
            seen.add(manager_id)
            current = employee_by_id[manager_id]
            depth += 1
            if depth > 6:
                raise ValueError("employee hierarchy exceeds maximum depth 6")

    for employee in terminated:
        termination_date = date.fromisoformat(employee["termination_date"])
        if not as_of - timedelta(days=365) < termination_date <= as_of:
            raise ValueError("terminated employees must have left in the last 12 months")

    leave_keys: set[tuple[str, str]] = set()
    for leave in dataset["leave_records"]:
        employee = employee_by_id.get(leave["employee_id"])
        if employee is None:
            raise ValueError("leave record references an unknown employee")
        leave_key = (leave["employee_id"], leave["leave_start"])
        if leave_key in leave_keys:
            raise ValueError("leave records contain duplicate employee/date keys")
        leave_keys.add(leave_key)

        leave_start = date.fromisoformat(leave["leave_start"])
        leave_end = leave_start + timedelta(days=leave["days"] - 1)
        hire_date = date.fromisoformat(employee["hire_date"])
        if leave_start < hire_date:
            raise ValueError("leave record occurs before employee hire_date")
        if leave_start > as_of or leave_start < as_of - timedelta(days=364):
            raise ValueError("leave record is outside the 12-month seed window")
        if leave["days"] < 1 or leave_end.month != leave_start.month:
            raise ValueError("leave records must be positive and cannot span months")
        if employee["status"] == "TERMINATED":
            termination_date = date.fromisoformat(employee["termination_date"])
            if leave_end > termination_date:
                raise ValueError("leave record occurs after employee termination_date")

    recruitment = dataset["recruitment_events"]
    if len(recruitment) != 300:
        raise ValueError("recruitment dataset must contain 300 candidates")
    counts = Counter(item["month"] for item in recruitment)
    if set(counts.values()) != {25} or set(counts) != set(_month_keys(as_of)):
        raise ValueError("recruitment must contain 25 candidates in each of 12 months")


def dataset_checksum(dataset: dict[str, list[dict[str, Any]]]) -> str:
    """Return a stable SHA-256 digest independent of dictionary insertion order."""
    canonical = json.dumps(dataset, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class _BackoffBatchWriter(BatchWriter):
    """Boto3 BatchWriter with bounded exponential backoff for unprocessed items."""

    def __init__(
        self,
        table_name: str,
        client: Any,
        overwrite_by_pkeys: list[str],
        max_attempts: int = 8,
    ) -> None:
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least one")
        super().__init__(
            table_name,
            client,
            overwrite_by_pkeys=overwrite_by_pkeys,
        )
        self._max_attempts = max_attempts

    def _flush(self) -> None:
        if not self._items_buffer:
            return

        items_to_send = self._items_buffer[: self._flush_amount]
        self._items_buffer = self._items_buffer[self._flush_amount :]
        retryable_codes = {
            "ProvisionedThroughputExceededException",
            "ThrottlingException",
            "RequestLimitExceeded",
            "InternalServerError",
        }

        for attempt in range(self._max_attempts):
            try:
                response = self._client.batch_write_item(
                    RequestItems={self._table_name: items_to_send}
                )
            except ClientError as exc:
                code = exc.response.get("Error", {}).get("Code")
                if code not in retryable_codes or attempt + 1 >= self._max_attempts:
                    raise
                pending = items_to_send
            else:
                pending = response.get("UnprocessedItems", {}).get(
                    self._table_name, []
                )
                if not pending:
                    return

            if attempt + 1 >= self._max_attempts:
                raise RuntimeError(
                    f"DynamoDB left {len(pending)} items unprocessed after "
                    f"{self._max_attempts} attempts for {self._table_name}"
                )
            time.sleep(min(0.1 * (2**attempt), 2.0))
            items_to_send = pending


def _write_batch_with_backoff(
    table: Any,
    items: list[dict[str, Any]],
    key_fields: tuple[str, ...],
    max_attempts: int = 8,
) -> None:
    """Write a batch through Boto3's BatchWriter with bounded retry/backoff."""
    with _BackoffBatchWriter(
        table.name,
        table.meta.client,
        list(key_fields),
        max_attempts=max_attempts,
    ) as batch:
        for item in items:
            batch.put_item(Item=item)


def write_dataset(
    tables: dict[str, Any],
    dataset: dict[str, list[dict[str, Any]]],
    as_of: date = REFERENCE_DATE,
) -> None:
    """Write through caller-supplied DynamoDB table objects, including moto.

    Pass the same reference date used by generate_dataset(as_of=...). No boto3
    session/client is created here. Callers control the table endpoints.
    PutItem semantics make repeated runs idempotent for the declared table keys.
    """
    validate_dataset(dataset, as_of=as_of)
    missing = set(TABLE_KEYS) - set(tables)
    if missing:
        raise ValueError(f"missing table handles: {', '.join(sorted(missing))}")

    for table_name, key_fields in TABLE_KEYS.items():
        table = tables[table_name]
        items = dataset[table_name]
        for start in range(0, len(items), 25):
            _write_batch_with_backoff(
                table, items[start : start + 25], key_fields
            )


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("date must use YYYY-MM-DD") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Generate a deterministic synthetic workforce dataset locally."
    )
    parser.add_argument("--as-of", type=_parse_date, default=REFERENCE_DATE)
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="explicitly confirm that this invocation only generates and reports data",
    )
    args = parser.parse_args(argv)

    dataset = generate_dataset(args.as_of)
    active_distribution = dict(
        sorted(
            Counter(
                item["department"]
                for item in dataset["employees"]
                if item["status"] == "ACTIVE"
            ).items()
        )
    )
    summary = {
        "mode": "local-only; no AWS calls",
        "reference_date": args.as_of.isoformat(),
        "counts": {name: len(items) for name, items in dataset.items()},
        "active_department_distribution": active_distribution,
        "sha256": dataset_checksum(dataset),
    }
    print(json.dumps(summary, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
