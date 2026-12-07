"""Static contract tests for the WFA-008 DynamoDB Terraform module."""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "infra" / "modules" / "data"
MAIN_TF = MODULE / "main.tf"
OUTPUTS_TF = MODULE / "outputs.tf"

TABLES = {
    "employees": {
        "name": "employees",
        "hash_key": "employee_id",
        "range_key": None,
        "read": 5,
        "write": 5,
        "attributes": {"employee_id"},
    },
    "leave_records": {
        "name": "leave-records",
        "hash_key": "employee_id",
        "range_key": "leave_start",
        "read": 5,
        "write": 5,
        "attributes": {"employee_id", "leave_start"},
    },
    "recruitment_events": {
        "name": "recruitment-events",
        "hash_key": "month",
        "range_key": "candidate_id",
        "read": 4,
        "write": 4,
        "attributes": {"month", "candidate_id"},
    },
    "analytics": {
        "name": "analytics",
        "hash_key": "metric_name",
        "range_key": "date",
        "read": 6,
        "write": 6,
        "attributes": {"metric_name", "date"},
    },
    "attrition_risk": {
        "name": "attrition-risk",
        "hash_key": "period",
        "range_key": "employee_id",
        "read": 3,
        "write": 3,
        "attributes": {"period", "employee_id"},
    },
}


def resource_block(resource_name: str) -> str:
    source = MAIN_TF.read_text(encoding="utf-8")
    match = re.search(
        rf'resource\s+"aws_dynamodb_table"\s+"{resource_name}"\s*\{{(.*?)(?=\nresource\s+"aws_dynamodb_table"|\Z)',
        source,
        re.DOTALL,
    )
    assert match, f"missing DynamoDB resource {resource_name}"
    return match.group(1)


def test_module_defines_exact_five_tables_with_documented_keys_and_capacity() -> None:
    source = MAIN_TF.read_text(encoding="utf-8")
    assert source.count('resource "aws_dynamodb_table"') == 5
    total_read = 0
    total_write = 0

    for resource_name, contract in TABLES.items():
        block = resource_block(resource_name)
        assert f'wfa-${{var.environment}}-{contract["name"]}' in block
        assert re.search(r'hash_key\s*=\s*"' + re.escape(contract["hash_key"]) + r'"', block)
        if contract["range_key"]:
            assert re.search(r'range_key\s*=\s*"' + re.escape(contract["range_key"]) + r'"', block)
        else:
            assert "range_key" not in block
        assert re.search(r'billing_mode\s*=\s*"PROVISIONED"', block)
        assert re.search(r'read_capacity\s*=\s*' + str(contract["read"]), block)
        assert re.search(r'write_capacity\s*=\s*' + str(contract["write"]), block)
        attributes = set(re.findall(r'name\s*=\s*"([^"]+)"', "\n".join(
            re.findall(r'attribute\s*\{(.*?)\}', block, re.DOTALL)
        )))
        assert attributes == contract["attributes"]
        total_read += contract["read"]
        total_write += contract["write"]

    assert (total_read, total_write) == (23, 23)


def test_tables_use_aws_owned_encryption_and_disable_pitr_and_indexes() -> None:
    source = MAIN_TF.read_text(encoding="utf-8")
    assert "aws_backup" not in source
    assert "aws_appautoscaling" not in source
    for resource_name in TABLES:
        block = resource_block(resource_name)
        assert re.search(r"server_side_encryption\s*\{\s*enabled\s*=\s*true\s*\}", block)
        assert re.search(r"point_in_time_recovery\s*\{\s*enabled\s*=\s*false\s*\}", block)
        assert "kms_key_arn" not in block
        assert "global_secondary_index" not in block
        assert "local_secondary_index" not in block
        assert "tags = var.tags" in block


def test_ttl_is_enabled_only_on_analytics() -> None:
    for resource_name in TABLES:
        block = resource_block(resource_name)
        if resource_name == "analytics":
            assert re.search(
                r'ttl\s*\{\s*attribute_name\s*=\s*"ttl"\s*enabled\s*=\s*true\s*\}',
                block,
            )
        else:
            assert re.search(r"\bttl\s*\{", block) is None


def test_table_names_output_preserves_five_stable_keys_and_resource_names() -> None:
    output = OUTPUTS_TF.read_text(encoding="utf-8")
    for key in TABLES:
        assert re.search(
            rf"\b{key}\s*=\s*aws_dynamodb_table\.{key}\.name",
            output,
        )
