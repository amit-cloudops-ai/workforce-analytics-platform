"""Contract and moto integration tests for the deterministic seed dataset."""

from __future__ import annotations

import json
import subprocess
import sys
from collections import Counter
from copy import deepcopy
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import boto3
import pytest
from moto import mock_aws
from jsonschema import Draft202012Validator, FormatChecker

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from data.seed import (  # noqa: E402
    DEPARTMENTS,
    REFERENCE_DATE,
    _BackoffBatchWriter,
    dataset_checksum,
    generate_dataset,
    validate_dataset,
    write_dataset,
)

EXPECTED_CHECKSUM = "c88b82b26314e87abc0ee3b3fc6185d8d7fcea37778b9cdb24cc44abdf2cb375"


def _create_table(
    dynamodb: Any, table_name: str, partition_key: str, sort_key: str | None = None
) -> Any:
    key_schema = [{"AttributeName": partition_key, "KeyType": "HASH"}]
    attributes = [{"AttributeName": partition_key, "AttributeType": "S"}]
    if sort_key:
        key_schema.append({"AttributeName": sort_key, "KeyType": "RANGE"})
        attributes.append({"AttributeName": sort_key, "AttributeType": "S"})
    table = dynamodb.create_table(
        TableName=table_name,
        KeySchema=key_schema,
        AttributeDefinitions=attributes,
        ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
    )
    table.wait_until_exists()
    return table


def _table_snapshot(table: Any, sort_fields: tuple[str, ...]) -> list[dict[str, Any]]:
    items = table.scan()["Items"]
    return sorted(items, key=lambda item: tuple(item[field] for field in sort_fields))


def test_seed_counts_distribution_and_pinned_checksum() -> None:
    dataset = generate_dataset()

    assert len(dataset["employees"]) == 94
    assert len(dataset["leave_records"]) == 172
    assert len(dataset["recruitment_events"]) == 300
    active_distribution = Counter(
        employee["department"]
        for employee in dataset["employees"]
        if employee["status"] == "ACTIVE"
    )
    assert active_distribution == Counter(DEPARTMENTS)
    assert dataset_checksum(dataset) == EXPECTED_CHECKSUM



def test_generated_source_records_match_phase_one_schemas() -> None:
    dataset = generate_dataset()
    schema_dir = ROOT / "data" / "schemas"
    for table_name, rows in dataset.items():
        with (schema_dir / f"{table_name}.schema.json").open(encoding="utf-8") as handle:
            schema = json.load(handle)
        validator = Draft202012Validator(schema, format_checker=FormatChecker())
        for row in rows:
            validator.validate(row)


def test_validator_rejects_leave_after_termination() -> None:
    dataset = deepcopy(generate_dataset())
    terminated = next(
        employee for employee in dataset["employees"]
        if employee["status"] == "TERMINATED"
    )
    termination_date = date.fromisoformat(terminated["termination_date"])
    invalid_leave_date = termination_date + timedelta(days=1)
    existing_dates = {
        row["leave_start"] for row in dataset["leave_records"]
        if row["employee_id"] == terminated["employee_id"]
    }
    while invalid_leave_date.isoformat() in existing_dates:
        invalid_leave_date += timedelta(days=1)
    assert invalid_leave_date <= REFERENCE_DATE

    dataset["leave_records"].append(
        {
            "employee_id": terminated["employee_id"],
            "leave_start": invalid_leave_date.isoformat(),
            "days": 1,
            "type": "annual",
        }
    )
    with pytest.raises(ValueError, match="after employee termination_date"):
        validate_dataset(dataset)

def test_batch_writer_retries_unprocessed_items_with_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class StubClient:
        def __init__(self) -> None:
            self.requests: list[dict[str, Any]] = []

        def batch_write_item(self, RequestItems: dict[str, Any]) -> dict[str, Any]:
            self.requests.append(RequestItems)
            if len(self.requests) == 1:
                return {"UnprocessedItems": RequestItems}
            return {"UnprocessedItems": {}}

    delays: list[float] = []
    monkeypatch.setattr("data.seed.time.sleep", delays.append)
    client = StubClient()

    with _BackoffBatchWriter(
        "employees", client, ["employee_id"], max_attempts=3
    ) as batch:
        batch.put_item(Item={"employee_id": "E0001"})

    assert len(client.requests) == 2
    assert delays == [0.1]


def test_batch_writer_stops_after_bounded_unprocessed_retries(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class StubClient:
        def __init__(self) -> None:
            self.calls = 0

        def batch_write_item(self, RequestItems: dict[str, Any]) -> dict[str, Any]:
            self.calls += 1
            return {"UnprocessedItems": RequestItems}

    delays: list[float] = []
    monkeypatch.setattr("data.seed.time.sleep", delays.append)
    client = StubClient()

    with pytest.raises(RuntimeError, match="after 2 attempts"):
        with _BackoffBatchWriter(
            "employees", client, ["employee_id"], max_attempts=2
        ) as batch:
            batch.put_item(Item={"employee_id": "E0001"})

    assert client.calls == 2
    assert delays == [0.1]


def test_generator_is_repeatable() -> None:
    assert generate_dataset() == generate_dataset()


def test_seed_obeys_hierarchy_leave_and_recruitment_contracts() -> None:
    dataset = generate_dataset()
    validate_dataset(dataset, as_of=REFERENCE_DATE)

    employees = {item["employee_id"]: item for item in dataset["employees"]}
    roots = [item for item in employees.values() if "manager_id" not in item]
    assert len(roots) == 1

    for employee in employees.values():
        assert 1 <= employee["performance_score"] <= 5
        manager_id = employee.get("manager_id")
        if manager_id:
            assert manager_id in employees
            assert employees[manager_id]["status"] == "ACTIVE"

    for leave in dataset["leave_records"]:
        start = date.fromisoformat(leave["leave_start"])
        end = start + timedelta(days=leave["days"] - 1)
        employee = employees[leave["employee_id"]]
        assert start >= date.fromisoformat(employee["hire_date"])
        if employee["status"] == "TERMINATED":
            assert end <= date.fromisoformat(employee["termination_date"])
        assert (start.year, start.month) == (end.year, end.month)

    monthly_candidates = Counter(
        event["month"] for event in dataset["recruitment_events"]
    )
    assert len(monthly_candidates) == 12
    assert set(monthly_candidates.values()) == {25}


def test_seed_cli_reports_counts_and_checksum_without_aws_calls() -> None:
    completed = subprocess.run(
        [sys.executable, str(ROOT / "data" / "seed.py"), "--dry-run"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    summary = json.loads(completed.stdout)

    assert summary["mode"] == "local-only; no AWS calls"
    assert summary["counts"] == {
        "employees": 94,
        "leave_records": 172,
        "recruitment_events": 300,
    }
    assert summary["sha256"] == EXPECTED_CHECKSUM


@mock_aws
def test_moto_batch_write_is_idempotent() -> None:
    dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
    tables = {
        "employees": _create_table(dynamodb, "employees", "employee_id"),
        "leave_records": _create_table(
            dynamodb, "leave_records", "employee_id", "leave_start"
        ),
        "recruitment_events": _create_table(
            dynamodb, "recruitment_events", "month", "candidate_id"
        ),
    }
    as_of = date(2024, 11, 27)
    dataset = generate_dataset(as_of=as_of)

    write_dataset(tables, dataset, as_of=as_of)
    first_snapshot = {
        "employees": _table_snapshot(tables["employees"], ("employee_id",)),
        "leave_records": _table_snapshot(
            tables["leave_records"], ("employee_id", "leave_start")
        ),
        "recruitment_events": _table_snapshot(
            tables["recruitment_events"], ("month", "candidate_id")
        ),
    }

    write_dataset(tables, dataset, as_of=as_of)
    second_snapshot = {
        "employees": _table_snapshot(tables["employees"], ("employee_id",)),
        "leave_records": _table_snapshot(
            tables["leave_records"], ("employee_id", "leave_start")
        ),
        "recruitment_events": _table_snapshot(
            tables["recruitment_events"], ("month", "candidate_id")
        ),
    }

    assert first_snapshot == second_snapshot
    assert len(second_snapshot["employees"]) == 94
    assert len(second_snapshot["leave_records"]) == 172
    assert len(second_snapshot["recruitment_events"]) == 300
