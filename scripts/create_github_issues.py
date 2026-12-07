#!/usr/bin/env python3
"""Idempotently sync backlog labels, milestones, issues and PRs from docs/backlog.json.

Usage:
  gh auth login
  python3 scripts/create_github_issues.py                 # dry run
  python3 scripts/create_github_issues.py --apply          # create/update GitHub metadata

Requires the GitHub CLI (gh). Dry-run reads current GitHub state but makes no changes.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

BACKLOG = Path(__file__).resolve().parent.parent / "docs" / "backlog.json"
WORK_ITEM_RE = re.compile(r"^(WFA-\d{3}):")


def gh(*args: str, input_text: str | None = None, check: bool = True) -> str:
    result = subprocess.run(
        ["gh", *args],
        input=input_text,
        capture_output=True,
        text=True,
        check=False,
    )
    if check and result.returncode != 0:
        sys.exit(f"gh {' '.join(args)} failed:\n{result.stderr}")
    return result.stdout


def work_item_id(title: str) -> str | None:
    match = WORK_ITEM_RE.match(title)
    return match.group(1) if match else None


def issue_body(issue: dict[str, Any]) -> str:
    lines = [
        f"**Workstream:** {issue['workstream']} | **Milestone:** {issue['milestone']}",
        "",
        "## Goal",
        issue["goal"],
        "",
        "## Allowed paths (touch nothing else)",
        *[f"- `{path}`" for path in issue["paths"]],
        "",
        "## Acceptance criteria",
        *[f"- [ ] {criterion}" for criterion in issue["acceptance"]],
        "",
        f"## Depends on\n{', '.join(issue['depends_on']) or 'none'}",
        "",
        "## Rules",
        "Read AGENTS.md first. One issue = one branch = one PR. Run make verify before and after.",
    ]
    return "\n".join(lines)


def index_work_items(items: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Index every matching GitHub record; historical duplicates are valid audit history."""
    indexed: dict[str, list[dict[str, Any]]] = {}
    for item in items:
        item_id = work_item_id(item["title"])
        if item_id is None:
            continue
        indexed.setdefault(item_id, []).append(item)
    return indexed


def build_plan(
    data: dict[str, Any],
    existing_issues: list[dict[str, Any]],
    existing_prs: list[dict[str, Any]],
    existing_milestones: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    issue_index = index_work_items(existing_issues)
    pr_index = index_work_items(existing_prs)
    plan: list[dict[str, Any]] = []
    for name, color in data["labels"].items():
        plan.append({"action": "ensure_label", "name": name, "color": color})

    milestone_titles = {milestone["title"] for milestone in existing_milestones}
    for title in data["milestones"]:
        if title not in milestone_titles:
            plan.append({"action": "create_milestone", "title": title})

    for item in data["issues"]:
        item_id = item["id"]
        labels = ["task", data["workstream_labels"][item["workstream"]]]
        existing_issue_records = issue_index.get(item_id, [])
        existing_pr_records = pr_index.get(item_id, [])
        for existing in existing_issue_records:
            plan.append({
                "action": "update_issue",
                "number": existing["number"],
                "id": item_id,
                "labels": labels,
                "milestone": item["milestone"],
            })
        for existing in existing_pr_records:
            plan.append({
                "action": "update_pr",
                "number": existing["number"],
                "id": item_id,
                "labels": labels,
                "milestone": item["milestone"],
            })
        if not existing_issue_records and not existing_pr_records:
            plan.append({
                "action": "create_issue",
                "id": item_id,
                "title": f"{item_id}: {item['title']}",
                "labels": labels,
                "milestone": item["milestone"],
                "body": issue_body(item),
            })
    return plan


def execute_plan(
    plan: list[dict[str, Any]],
    repo: str,
    apply: bool,
    runner: Callable[..., str] = gh,
) -> None:
    for action in plan:
        kind = action["action"]
        if kind == "ensure_label":
            print(f"label: {action['name']}")
            if apply:
                runner(
                    "label", "create", action["name"], "--color", action["color"],
                    "--repo", repo, "--force"
                )
        elif kind == "create_milestone":
            print(f"milestone: {action['title']}")
            if apply:
                runner("api", f"repos/{repo}/milestones", "-f", f"title={action['title']}")
        elif kind in {"update_issue", "update_pr"}:
            noun = "issue" if kind == "update_issue" else "PR"
            print(
                f"update {noun} #{action['number']} ({action['id']}): "
                f"labels + milestone {action['milestone']}"
            )
            if apply:
                runner(
                    "issue" if kind == "update_issue" else "pr",
                    "edit",
                    str(action["number"]),
                    "--repo",
                    repo,
                    "--add-label",
                    ",".join(action["labels"]),
                    "--milestone",
                    action["milestone"],
                )
        elif kind == "create_issue":
            print(f"create issue: {action['title']}")
            if apply:
                runner(
                    "issue",
                    "create",
                    "--repo",
                    repo,
                    "--title",
                    action["title"],
                    "--body-file",
                    "-",
                    "--milestone",
                    action["milestone"],
                    "--label",
                    ",".join(action["labels"]),
                    input_text=action["body"],
                )
        else:
            raise ValueError(f"Unknown plan action: {kind}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", help="owner/name (default: from backlog.json)")
    parser.add_argument(
        "--apply",
        action="store_true",
        help="create/update GitHub metadata (default: dry run)",
    )
    args = parser.parse_args()

    data = json.loads(BACKLOG.read_text(encoding="utf-8"))
    repo = args.repo or data["repo"]

    existing_issues = json.loads(
        gh("issue", "list", "--repo", repo, "--state", "all", "--limit", "500", "--json", "number,title")
    )
    existing_prs = json.loads(
        gh("pr", "list", "--repo", repo, "--state", "all", "--limit", "500", "--json", "number,title")
    )
    existing_milestones = json.loads(
        gh("api", f"repos/{repo}/milestones?state=all&per_page=100")
    )

    plan = build_plan(data, existing_issues, existing_prs, existing_milestones)
    print(f"[{'APPLY' if args.apply else 'DRY RUN'}] repo={repo}, {len(data['issues'])} backlog items")
    execute_plan(plan, repo, args.apply)
    if not args.apply:
        print("\nDry run only. Re-run with --apply to sync labels, milestones, issues and PRs.")


if __name__ == "__main__":
    main()
