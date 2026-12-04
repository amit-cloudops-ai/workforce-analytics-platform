"""Validate every checked-in frontend mock against the OpenAPI 200-response schema."""

from __future__ import annotations

import json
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
