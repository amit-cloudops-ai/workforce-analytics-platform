from __future__ import annotations

import importlib.util
from pathlib import Path
from unittest.mock import Mock

SCRIPT_PATH = Path(__file__).resolve().parents[2] / "scripts" / "create_github_issues.py"
SPEC = importlib.util.spec_from_file_location("create_github_issues", SCRIPT_PATH)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
build_plan = MODULE.build_plan
execute_plan = MODULE.execute_plan


def sample_data():
    return {
        "repo": "org/repo",
        "milestones": ["M1 Foundation", "M2 Data"],
        "labels": {"task": "0e8a16", "ws:A-platform": "1d76db"},
        "workstream_labels": {"A": "ws:A-platform"},
        "issues": [
            {
                "id": "WFA-001",
                "workstream": "A",
                "milestone": "M1 Foundation",
                "title": "Repo governance",
                "goal": "Protect main",
                "paths": ["docs/09-bootstrap-console-guide.md"],
                "acceptance": ["Ruleset is active"],
                "depends_on": [],
            },
            {
                "id": "WFA-005",
                "workstream": "A",
                "milestone": "M1 Foundation",
                "title": "Data schemas",
                "goal": "Validate schemas",
                "paths": ["data/schemas/**"],
                "acceptance": ["Schemas validate"],
                "depends_on": [],
            },
            {
                "id": "WFA-006",
                "workstream": "A",
                "milestone": "M2 Data",
                "title": "API mocks",
                "goal": "Add mocks",
                "paths": ["frontend/mock/**"],
                "acceptance": ["All endpoints have mocks"],
                "depends_on": [],
            },
        ],
    }


def test_plan_updates_existing_issue_and_existing_pr_and_creates_only_missing_issue():
    plan = build_plan(
        sample_data(),
        existing_issues=[{"number": 2, "title": "WFA-001: Repo governance"}],
        existing_prs=[{"number": 1, "title": "WFA-005: Add schemas"}],
        existing_milestones=[{"title": "M1 Foundation"}],
    )

    actions = [action["action"] for action in plan]
    assert actions.count("update_issue") == 1
    assert actions.count("update_pr") == 1
    assert actions.count("create_issue") == 1
    assert actions.count("create_milestone") == 1
    assert next(a for a in plan if a["action"] == "update_pr")["number"] == 1
    assert next(a for a in plan if a["action"] == "create_issue")["id"] == "WFA-006"


def test_dry_run_never_calls_mutating_github_commands():
    runner = Mock()
    plan = [
        {"action": "ensure_label", "name": "task", "color": "0e8a16"},
        {"action": "create_milestone", "title": "M1 Foundation"},
        {
            "action": "update_issue",
            "number": 2,
            "id": "WFA-001",
            "labels": ["task"],
            "milestone": "M1 Foundation",
        },
    ]

    execute_plan(plan, "org/repo", apply=False, runner=runner)

    runner.assert_not_called()


def test_apply_updates_existing_issue_and_pr_and_creates_missing_issue():
    runner = Mock()
    plan = [
        {
            "action": "update_issue",
            "number": 2,
            "id": "WFA-001",
            "labels": ["task", "ws:A"],
            "milestone": "M1",
        },
        {
            "action": "update_pr",
            "number": 1,
            "id": "WFA-005",
            "labels": ["task", "ws:B"],
            "milestone": "M1",
        },
        {
            "action": "create_issue",
            "id": "WFA-006",
            "title": "WFA-006: Mocks",
            "labels": ["task", "ws:C"],
            "milestone": "M2",
            "body": "body",
        },
    ]

    execute_plan(plan, "org/repo", apply=True, runner=runner)

    assert runner.call_count == 3
    assert runner.call_args_list[0].args[:3] == ("issue", "edit", "2")
    assert runner.call_args_list[1].args[:3] == ("pr", "edit", "1")
    assert runner.call_args_list[2].args[:4] == ("issue", "create", "--repo", "org/repo")


def test_same_work_item_issue_and_pr_are_both_updated_without_creating_duplicate():
    plan = build_plan(
        sample_data(),
        existing_issues=[{"number": 2, "title": "WFA-001: Repo governance"}],
        existing_prs=[
            {"number": 41, "title": "WFA-001: Record governance audit"},
            {"number": 1, "title": "WFA-005: Add schemas"},
        ],
        existing_milestones=[{"title": "M1 Foundation"}],
    )

    wfa001_actions = [action for action in plan if action.get("id") == "WFA-001"]
    assert {action["action"] for action in wfa001_actions} == {"update_issue", "update_pr"}
    assert not any(
        action.get("id") == "WFA-001" and action["action"] == "create_issue"
        for action in plan
    )
