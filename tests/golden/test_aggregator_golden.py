"""Full-output golden fingerprints for the deterministic aggregator."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

import boto3
import pytest
from moto import mock_aws

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from data.seed import dataset_checksum, generate_dataset  # noqa: E402
from services.aggregator.handler import run_aggregation  # noqa: E402

AS_OF = date(2026, 11, 27)
SEED_SHA256 = "5c8a43ff130332e78bdd3956528b1aab169e0f84162a8cbcc9c89b324084c9b3"


def _create_table(
    dynamodb,
    name: str,
    partition_key: str,
    sort_key: str | None = None,
):
    key_schema = [{"AttributeName": partition_key, "KeyType": "HASH"}]
    attributes = [{"AttributeName": partition_key, "AttributeType": "S"}]
    if sort_key:
        key_schema.append({"AttributeName": sort_key, "KeyType": "RANGE"})
        attributes.append({"AttributeName": sort_key, "AttributeType": "S"})
    table = dynamodb.create_table(
        TableName=name,
        KeySchema=key_schema,
        AttributeDefinitions=attributes,
        ProvisionedThroughput={"ReadCapacityUnits": 1, "WriteCapacityUnits": 1},
    )
    table.wait_until_exists()
    return table


def _normalise_rows(rows: list[dict]) -> list[dict]:
    normalised = []
    for row in rows:
        normalised.append({
            key: str(value) if isinstance(value, Decimal) else value
            for key, value in row.items()
        })
    return normalised


def _build_outputs() -> tuple[list[dict], list[dict]]:
    """Build the reference output using only deterministic seed data and moto."""
    with mock_aws():
        dynamodb = boto3.resource("dynamodb", region_name="ap-south-1")
        employees = _create_table(dynamodb, "employees", "employee_id")
        leave = _create_table(dynamodb, "leave_records", "employee_id", "leave_start")
        recruitment = _create_table(
            dynamodb, "recruitment_events", "month", "candidate_id"
        )
        analytics = _create_table(dynamodb, "analytics", "metric_name", "date")
        risk = _create_table(dynamodb, "attrition_risk", "period", "employee_id")

        dataset = generate_dataset(AS_OF)
        assert dataset_checksum(dataset) == SEED_SHA256
        for table, key in (
            (employees, "employees"),
            (leave, "leave_records"),
            (recruitment, "recruitment_events"),
        ):
            with table.batch_writer() as writer:
                for row in dataset[key]:
                    writer.put_item(Item=row)

        environment = {
            "EMPLOYEES_TABLE": employees.name,
            "LEAVE_RECORDS_TABLE": leave.name,
            "RECRUITMENT_EVENTS_TABLE": recruitment.name,
            "ANALYTICS_TABLE": analytics.name,
            "ATTRITION_RISK_TABLE": risk.name,
        }
        fixed_now = datetime(2026, 11, 27, 20, 0, tzinfo=UTC)
        with patch.dict(os.environ, environment):
            result = run_aggregation(
                {"as_of": AS_OF.isoformat()}, dynamodb=dynamodb, now=fixed_now
            )
        assert result["status"] == "ok"

        analytics_rows = sorted(
            analytics.scan()["Items"],
            key=lambda row: (row["metric_name"], row["date"]),
        )
        risk_rows = sorted(
            risk.scan()["Items"],
            key=lambda row: (row["period"], row["employee_id"]),
        )
        return _normalise_rows(analytics_rows), _normalise_rows(risk_rows)


def _fingerprint(rows: list[dict]) -> dict[str, str | int]:
    canonical = json.dumps(
        rows, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return {
        "as_of": AS_OF.isoformat(),
        "seed_sha256": SEED_SHA256,
        "row_count": len(rows),
        "sha256": hashlib.sha256(canonical).hexdigest(),
    }


@pytest.fixture(scope="module")
def golden_outputs() -> tuple[list[dict], list[dict]]:
    return _build_outputs()


def test_analytics_matches_committed_golden_file(golden_outputs):
    analytics_rows, _ = golden_outputs
    expected = json.loads(
        (Path(__file__).parent / "expected_analytics.json").read_text()
    )
    actual = _fingerprint(analytics_rows)
    assert actual == expected, (
        "Analytics golden changed. Review the calculation/contract changes, then run "
        f"python tests/golden/test_aggregator_golden.py --regenerate. Actual: {actual}"
    )


def test_attrition_risk_matches_committed_golden_file(golden_outputs):
    _, risk_rows = golden_outputs
    expected = json.loads(
        (Path(__file__).parent / "expected_risk.json").read_text()
    )
    actual = _fingerprint(risk_rows)
    assert actual == expected, (
        "Attrition golden changed. Review the scoring/formula changes, then run "
        f"python tests/golden/test_aggregator_golden.py --regenerate. Actual: {actual}"
    )


if __name__ == "__main__":
    if sys.argv[1:] != ["--regenerate"]:
        raise SystemExit("Usage: python tests/golden/test_aggregator_golden.py --regenerate")
    analytics_rows, risk_rows = _build_outputs()
    for filename, rows in (
        ("expected_analytics.json", analytics_rows),
        ("expected_risk.json", risk_rows),
    ):
        (Path(__file__).parent / filename).write_text(
            json.dumps(_fingerprint(rows), indent=2) + "\n",
            encoding="utf-8",
        )
    print("Golden fingerprints regenerated. Review and commit both JSON files.")
