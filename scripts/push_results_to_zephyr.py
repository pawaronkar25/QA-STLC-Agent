"""Push STLC execution results from 05_test_execution.json to Zephyr Scale."""

from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

SCRIPTS_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPTS_DIR.parent
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from schema import (  # noqa: E402
    ARTIFACT_TEST_CASES,
    ARTIFACT_TEST_EXECUTION,
    TestCaseDevelopmentOutput,
    TestExecutionOutput,
    TestExecutionResult,
    load_and_validate_artifact,
    save_story_artifact,
)

load_dotenv(PROJECT_ROOT / ".env")

STORIES_DIR = PROJECT_ROOT / "data" / "stories"

PUSHABLE_STATUSES = frozenset({"pass", "fail", "blocked"})

ZEPHYR_STATUS_NAMES = {
    "pass": "Pass",
    "fail": "Fail",
    "blocked": "Blocked",
}


@dataclass
class ResultsPushPlan:
    issue_key: str
    project_key: str
    test_cycle_key: str
    to_push: int
    to_update: int
    to_skip_status: int
    missing_case_keys: list[str]
    execution: TestExecutionOutput
    test_cases_doc: TestCaseDevelopmentOutput


def _project_key(issue_key: str) -> str:
    return issue_key.split("-", 1)[0]


def _zephyr_status_name(status: str) -> str:
    normalized = status.strip().lower()
    if normalized not in PUSHABLE_STATUSES:
        raise ValueError(f"Status {status!r} is not pushable to Zephyr")
    return ZEPHYR_STATUS_NAMES[normalized]


def _load_artifacts(issue_key: str) -> tuple[TestExecutionOutput, TestCaseDevelopmentOutput]:
    execution_path = STORIES_DIR / issue_key / ARTIFACT_TEST_EXECUTION
    test_cases_path = STORIES_DIR / issue_key / ARTIFACT_TEST_CASES

    if not execution_path.is_file():
        raise FileNotFoundError(f"Execution artifact not found: {execution_path}")
    if not test_cases_path.is_file():
        raise FileNotFoundError(f"Test cases artifact not found: {test_cases_path}")

    execution = load_and_validate_artifact(execution_path)
    test_cases_doc = load_and_validate_artifact(test_cases_path)

    if not isinstance(execution, TestExecutionOutput):
        raise TypeError("Expected TestExecutionOutput")
    if not isinstance(test_cases_doc, TestCaseDevelopmentOutput):
        raise TypeError("Expected TestCaseDevelopmentOutput")

    if execution.source_issue_key != issue_key:
        raise ValueError(
            f"Execution source_issue_key mismatch: {execution.source_issue_key!r} != {issue_key!r}"
        )
    if test_cases_doc.source_issue_key != issue_key:
        raise ValueError(
            f"Test cases source_issue_key mismatch: {test_cases_doc.source_issue_key!r} != {issue_key!r}"
        )
    return execution, test_cases_doc


def _classify_result(
    result: TestExecutionResult,
    case_keys: dict[str, str | None],
) -> str:
    normalized_status = result.status.strip().lower()
    if normalized_status not in PUSHABLE_STATUSES:
        return "skip_status"
    if not case_keys.get(result.test_case_id):
        return "missing_case_key"
    if result.zephyr_execution_key:
        return "update"
    return "push"


def plan_push_results(issue_key: str) -> ResultsPushPlan:
    execution, test_cases_doc = _load_artifacts(issue_key)

    if not execution.execution_results:
        raise ValueError(
            "execution_results is empty — refusing to push placeholder or fabricated results. "
            "Record real test outcomes in 05_test_execution.json first."
        )

    if not test_cases_doc.test_cycle_key:
        raise ValueError(
            "test_cycle_key is missing from 03_test_cases.json. "
            "Run push_test_cases_to_zephyr.py --yes before pushing results."
        )

    case_keys = {
        tc.test_case_id: tc.zephyr_test_case_key for tc in test_cases_doc.test_cases
    }

    to_push = 0
    to_update = 0
    to_skip_status = 0
    missing_case_keys: list[str] = []

    for result in execution.execution_results:
        category = _classify_result(result, case_keys)
        if category == "push":
            to_push += 1
        elif category == "update":
            to_update += 1
        elif category == "missing_case_key":
            missing_case_keys.append(result.test_case_id)
        else:
            to_skip_status += 1

    return ResultsPushPlan(
        issue_key=issue_key,
        project_key=_project_key(issue_key),
        test_cycle_key=test_cases_doc.test_cycle_key,
        to_push=to_push,
        to_update=to_update,
        to_skip_status=to_skip_status,
        missing_case_keys=missing_case_keys,
        execution=execution,
        test_cases_doc=test_cases_doc,
    )


def print_dry_run_plan(plan: ResultsPushPlan) -> None:
    parts = [
        f"About to push {plan.to_push} execution result(s) and update {plan.to_update} "
        f"in Zephyr project {plan.project_key}, cycle {plan.test_cycle_key}, "
        f"for story {plan.issue_key}."
    ]
    if plan.to_skip_status:
        parts.append(f"{plan.to_skip_status} result(s) with non-pushable status will be skipped.")
    if plan.missing_case_keys:
        parts.append(
            f"{len(plan.missing_case_keys)} result(s) missing zephyr_test_case_key will fail: "
            + ", ".join(plan.missing_case_keys)
            + "."
        )
    parts.append("Re-run with --yes to proceed.")
    print(" ".join(parts))


def push_results(issue_key: str) -> tuple[int, int, list[str]]:
    """Push execution results to Zephyr; returns (pushed, updated, failures)."""
    from zephyr_client import (  # noqa: E402
        ZephyrAPIError,
        ZephyrAuthError,
        ZephyrClient,
    )

    plan = plan_push_results(issue_key)
    execution = plan.execution
    case_keys = {
        tc.test_case_id: tc.zephyr_test_case_key for tc in plan.test_cases_doc.test_cases
    }
    project_key = plan.project_key
    cycle_key = plan.test_cycle_key

    client = ZephyrClient()
    pushed = 0
    updated = 0
    failures: list[str] = []

    for result in execution.execution_results:
        failure_prefix = result.test_case_id
        category = _classify_result(result, case_keys)

        if category == "skip_status":
            continue
        if category == "missing_case_key":
            failures.append(
                f"{failure_prefix}: no zephyr_test_case_key in 03_test_cases.json — "
                "run push_test_cases_to_zephyr.py --yes first"
            )
            continue

        try:
            status_name = _zephyr_status_name(result.status)
        except ValueError as exc:
            failures.append(f"{failure_prefix}: {exc}")
            continue

        try:
            if category == "update":
                execution_key = client.update_test_execution(
                    result.zephyr_execution_key or "",
                    status_name,
                )
                updated += 1
            else:
                execution_key = client.create_test_execution(
                    project_key=project_key,
                    test_case_key=case_keys[result.test_case_id] or "",
                    test_cycle_key=cycle_key,
                    status_name=status_name,
                )
                pushed += 1

            result.zephyr_execution_key = execution_key
            result.zephyr_test_cycle_key = cycle_key
        except ZephyrAuthError as exc:
            failures.append(f"{failure_prefix}: authentication failed — {exc}")
            break
        except ZephyrAPIError as exc:
            failures.append(f"{failure_prefix}: {exc}")

    save_story_artifact(
        issue_key,
        ARTIFACT_TEST_EXECUTION,
        execution,
        base_dir=STORIES_DIR,
    )
    return pushed, updated, failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Push execution results from 05_test_execution.json to Zephyr Scale.",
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
            plan = plan_push_results(args.issue_key)
            print_dry_run_plan(plan)
            return 0

        pushed, updated, failures = push_results(args.issue_key)
    except FileNotFoundError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1
    except RuntimeError as exc:
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 1
    except ValueError as exc:
        print(f"Refusing to push: {exc}", file=sys.stderr)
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
        f"{args.issue_key}: {pushed} pushed, {updated} updated, {len(failures)} failed"
    )
    for failure in failures:
        print(f"  - {failure}", file=sys.stderr)

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
