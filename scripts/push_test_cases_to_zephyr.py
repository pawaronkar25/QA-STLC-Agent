"""Push STLC test cases from 03_test_cases.json to Zephyr Scale."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from schema import (  # noqa: E402
    ARTIFACT_TEST_CASES,
    TestCase,
    TestCaseDevelopmentOutput,
    load_and_validate_artifact,
    save_story_artifact,
)

load_dotenv(PROJECT_ROOT / ".env")

STORIES_DIR = PROJECT_ROOT / "data" / "stories"


@dataclass
class TestCasePushPlan:
    issue_key: str
    project_key: str
    to_create: int
    to_skip: int
    create_cycle: bool
    cycle_name: str
    document: TestCaseDevelopmentOutput


def _project_key(issue_key: str) -> str:
    return issue_key.split("-", 1)[0]


def _issue_links(issue_key: str) -> list[dict[str, Any]]:
    return [{"issueKey": issue_key}]


def _zephyr_steps(test_case: TestCase) -> list[dict[str, Any]]:
    if not test_case.steps:
        return []
    steps: list[dict[str, Any]] = []
    last_index = len(test_case.steps) - 1
    for index, step in enumerate(test_case.steps):
        steps.append(
            {
                "description": step,
                "testData": "",
                "expectedResult": test_case.expected_result if index == last_index else "",
            }
        )
    return steps


def _load_test_cases(issue_key: str) -> TestCaseDevelopmentOutput:
    artifact_path = STORIES_DIR / issue_key / ARTIFACT_TEST_CASES
    if not artifact_path.is_file():
        raise FileNotFoundError(f"Test cases artifact not found: {artifact_path}")

    output = load_and_validate_artifact(artifact_path)
    if not isinstance(output, TestCaseDevelopmentOutput):
        raise TypeError("Expected TestCaseDevelopmentOutput")

    if output.source_issue_key != issue_key:
        raise ValueError(
            f"source_issue_key mismatch: file has {output.source_issue_key!r}, "
            f"expected {issue_key!r}"
        )
    return output


def plan_push_test_cases(issue_key: str) -> TestCasePushPlan:
    output = _load_test_cases(issue_key)
    to_skip = sum(1 for tc in output.test_cases if tc.zephyr_test_case_key)
    to_create = len(output.test_cases) - to_skip
    cycle_name = f"{output.source_issue_key} - STLC Cycle"
    return TestCasePushPlan(
        issue_key=issue_key,
        project_key=_project_key(issue_key),
        to_create=to_create,
        to_skip=to_skip,
        create_cycle=not bool(output.test_cycle_key),
        cycle_name=cycle_name,
        document=output,
    )


def print_dry_run_plan(plan: TestCasePushPlan) -> None:
    parts = [
        f"About to create {plan.to_create} test case(s) in Zephyr project "
        f"{plan.project_key}, linked to {plan.issue_key}."
    ]
    if plan.create_cycle:
        parts.append(f'Will create test cycle "{plan.cycle_name}".')
    elif plan.to_create:
        parts.append(f'Will reuse existing test cycle {plan.document.test_cycle_key}.')
    if plan.to_skip:
        parts.append(f"{plan.to_skip} test case(s) already linked will be skipped.")
    parts.append("Re-run with --yes to proceed.")
    print(" ".join(parts))


def push_test_cases(issue_key: str) -> tuple[int, int, list[str]]:
    """Push test cases to Zephyr; returns (created, skipped, failures)."""
    from zephyr_client import (  # noqa: E402
        ZephyrAPIError,
        ZephyrAuthError,
        ZephyrClient,
    )

    plan = plan_push_test_cases(issue_key)
    output = plan.document
    client = ZephyrClient()
    project_key = plan.project_key

    if plan.create_cycle:
        output.test_cycle_key = client.create_test_cycle(
            project_key=project_key,
            name=plan.cycle_name,
            description=f"STLC test cycle for Jira story {output.source_issue_key}",
        )

    created = 0
    skipped = 0
    failures: list[str] = []

    for test_case in output.test_cases:
        if test_case.zephyr_test_case_key:
            skipped += 1
            continue

        try:
            test_case.zephyr_test_case_key = client.create_test_case(
                project_key=project_key,
                name=test_case.title,
                objective=f"STLC {test_case.test_case_id} ({', '.join(test_case.requirement_ids)})",
                precondition="\n".join(test_case.preconditions) or None,
                steps=_zephyr_steps(test_case),
                issue_links=_issue_links(output.source_issue_key),
            )
            created += 1
        except ZephyrAuthError as exc:
            failures.append(f"{test_case.test_case_id}: authentication failed — {exc}")
            break
        except ZephyrAPIError as exc:
            failures.append(f"{test_case.test_case_id}: {exc}")

    save_story_artifact(
        issue_key,
        ARTIFACT_TEST_CASES,
        output,
        base_dir=STORIES_DIR,
    )
    return created, skipped, failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Push test cases from 03_test_cases.json to Zephyr Scale.",
    )
    parser.add_argument("issue_key", help="Jira issue key, e.g. PROJ-123")
    parser.add_argument(
        "--yes",
        action="store_true",
        help="Confirm and push to Zephyr (default is dry-run plan only)",
    )
    args = parser.parse_args(argv)

    try:
        if not args.yes:
            plan = plan_push_test_cases(args.issue_key)
            print_dry_run_plan(plan)
            return 0

        created, skipped, failures = push_test_cases(args.issue_key)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Validation error: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        exc_type = type(exc).__name__
        if exc_type == "ZephyrAuthError":
            print(f"Authentication error: {exc}", file=sys.stderr)
            return 1
        if exc_type == "ZephyrAPIError":
            print(f"Zephyr API error: {exc}", file=sys.stderr)
            return 1
        raise

    print(
        f"{args.issue_key}: {created} created, {skipped} skipped (already linked), "
        f"{len(failures)} failed"
    )
    for failure in failures:
        print(f"  - {failure}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
