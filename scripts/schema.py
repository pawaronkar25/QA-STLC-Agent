"""Pydantic models for Jira stories and STLC artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# UserStory nested types
# ---------------------------------------------------------------------------


class StoryComment(BaseModel):
    author: str
    body: str
    created: str


class StorySubtask(BaseModel):
    key: str
    summary: str
    status: str


class LinkedIssue(BaseModel):
    key: str
    type: str
    summary: str


class StoryAttachment(BaseModel):
    filename: str
    url: str


class UserStory(BaseModel):
    issue_key: str
    summary: str
    description: str
    acceptance_criteria: str | None = None
    priority: str
    status: str
    assignee: str
    reporter: str
    labels: list[str] = Field(default_factory=list)
    components: list[str] = Field(default_factory=list)
    comments: list[StoryComment] = Field(default_factory=list)
    subtasks: list[StorySubtask] = Field(default_factory=list)
    linked_issues: list[LinkedIssue] = Field(default_factory=list)
    attachments: list[StoryAttachment] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# STLC phase output models
# ---------------------------------------------------------------------------


class TestableRequirement(BaseModel):
    requirement_id: str
    description: str
    source: str
    testability_notes: str | None = None


class RequirementAnalysisOutput(BaseModel):
    source_issue_key: str
    testable_requirements: list[TestableRequirement] = Field(default_factory=list)
    ambiguities_flagged: list[str] = Field(default_factory=list)
    risk_areas: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    out_of_scope: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


class TestPlanOutput(BaseModel):
    source_issue_key: str
    test_strategy: str
    test_scope: str
    test_types: list[str] = Field(default_factory=list)
    entry_criteria: list[str] = Field(default_factory=list)
    exit_criteria: list[str] = Field(default_factory=list)
    resource_requirements: list[str] = Field(default_factory=list)
    schedule_estimate: str | None = None
    risks_and_mitigations: list[str] = Field(default_factory=list)


class TestCase(BaseModel):
    test_case_id: str
    scenario_id: str
    title: str
    preconditions: list[str] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)
    expected_result: str
    priority: str
    case_type: str
    requirement_ids: list[str] = Field(default_factory=list)
    zephyr_test_case_key: str | None = None


class TraceabilityEntry(BaseModel):
    requirement_id: str
    test_case_ids: list[str] = Field(default_factory=list)


class TestCaseDevelopmentOutput(BaseModel):
    source_issue_key: str
    test_cases: list[TestCase] = Field(default_factory=list)
    traceability_matrix: list[TraceabilityEntry] = Field(default_factory=list)
    coverage_summary: str | None = None
    automation_candidates: list[str] = Field(default_factory=list)
    blocked_scenarios: list[str] = Field(default_factory=list)
    test_cycle_key: str | None = None


class TestEnvironmentSetupOutput(BaseModel):
    source_issue_key: str
    environment_name: str
    environment_url: str | None = None
    setup_steps: list[str] = Field(default_factory=list)
    prerequisites: list[str] = Field(default_factory=list)
    configuration_details: dict[str, Any] = Field(default_factory=dict)
    test_data_requirements: list[str] = Field(default_factory=list)
    validation_checklist: list[str] = Field(default_factory=list)


class TestExecutionResult(BaseModel):
    test_case_id: str
    status: str
    actual_result: str | None = None
    executed_at: str | None = None
    notes: str | None = None
    zephyr_execution_key: str | None = None
    zephyr_test_cycle_key: str | None = None


class TestExecutionOutput(BaseModel):
    source_issue_key: str
    execution_results: list[TestExecutionResult] = Field(default_factory=list)
    pass_count: int = 0
    fail_count: int = 0
    blocked_count: int = 0
    skipped_count: int = 0
    defects_found: list[str] = Field(default_factory=list)
    execution_notes: str | None = None
    executed_by: str | None = None


class ClosureMetrics(BaseModel):
    """Standardized closure metrics — same shape for every story."""

    total_planned_test_cases: int = 0
    total_executed: int = 0
    pass_count: int = 0
    fail_count: int = 0
    blocked_count: int = 0
    skipped_count: int = 0
    pass_rate_executed: float | None = None
    defect_count: int = 0
    p1_test_cases_planned: int = 0
    p1_test_cases_executed: int = 0
    requirements_total: int = 0
    requirements_passed: int = 0
    requirements_failed: int = 0
    requirements_not_run: int = 0
    requirements_blocked: int = 0
    requirements_inferred: int = 0
    requirement_coverage: dict[str, str] = Field(default_factory=dict)


class TestClosureOutput(BaseModel):
    source_issue_key: str
    test_summary: str
    metrics: ClosureMetrics = Field(default_factory=ClosureMetrics)
    lessons_learned: list[str] = Field(default_factory=list)
    sign_off_recommendation: str
    open_items: list[str] = Field(default_factory=list)
    artifacts_delivered: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Canonical artifact filenames (STLC pipeline)
# ---------------------------------------------------------------------------

ARTIFACT_USER_STORY = "00_user_story.json"
ARTIFACT_REQUIREMENT_ANALYSIS = "01_requirement_analysis.json"
ARTIFACT_TEST_PLAN = "02_test_plan.json"
ARTIFACT_TEST_CASES = "03_test_cases.json"
ARTIFACT_TEST_ENVIRONMENT = "04_test_environment.json"
ARTIFACT_TEST_EXECUTION = "05_test_execution.json"
ARTIFACT_TEST_CLOSURE = "06_test_closure.json"

STLC_ARTIFACTS: dict[str, type[BaseModel]] = {
    ARTIFACT_USER_STORY: UserStory,
    ARTIFACT_REQUIREMENT_ANALYSIS: RequirementAnalysisOutput,
    ARTIFACT_TEST_PLAN: TestPlanOutput,
    ARTIFACT_TEST_CASES: TestCaseDevelopmentOutput,
    ARTIFACT_TEST_ENVIRONMENT: TestEnvironmentSetupOutput,
    ARTIFACT_TEST_EXECUTION: TestExecutionOutput,
    ARTIFACT_TEST_CLOSURE: TestClosureOutput,
}

STLC_ARTIFACT_SEQUENCE: tuple[str, ...] = (
    ARTIFACT_USER_STORY,
    ARTIFACT_REQUIREMENT_ANALYSIS,
    ARTIFACT_TEST_PLAN,
    ARTIFACT_TEST_CASES,
    ARTIFACT_TEST_ENVIRONMENT,
    ARTIFACT_TEST_EXECUTION,
    ARTIFACT_TEST_CLOSURE,
)


def story_artifact_path(issue_key: str, artifact_filename: str, base_dir: str | Path = "data/stories") -> Path:
    """Return the canonical path for a story artifact."""
    if artifact_filename not in STLC_ARTIFACTS:
        raise ValueError(f"Unknown STLC artifact filename: {artifact_filename}")
    return Path(base_dir) / issue_key / artifact_filename


def validate_and_save(model_instance: BaseModel, filepath: str | Path) -> Path:
    """Re-validate a model instance and persist it as indented JSON."""
    validated = type(model_instance).model_validate(model_instance.model_dump())
    path = Path(filepath)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(validated.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    return path


def save_story_artifact(
    issue_key: str,
    artifact_filename: str,
    model_instance: BaseModel,
    base_dir: str | Path = "data/stories",
) -> Path:
    """Validate a model against its schema and write to the canonical artifact path."""
    expected_model = STLC_ARTIFACTS.get(artifact_filename)
    if expected_model is None:
        raise ValueError(f"Unknown STLC artifact filename: {artifact_filename}")
    if not isinstance(model_instance, expected_model):
        raise TypeError(
            f"Expected {expected_model.__name__} for {artifact_filename}, "
            f"got {type(model_instance).__name__}"
        )
    path = story_artifact_path(issue_key, artifact_filename, base_dir)
    return validate_and_save(model_instance, path)


def load_and_validate_artifact(filepath: str | Path) -> BaseModel:
    """Load JSON from disk and validate against the matching STLC pydantic model."""
    path = Path(filepath)
    artifact_filename = path.name
    model_cls = STLC_ARTIFACTS.get(artifact_filename)
    if model_cls is None:
        raise ValueError(f"No STLC model registered for filename: {artifact_filename}")
    data = json.loads(path.read_text(encoding="utf-8"))
    return model_cls.model_validate(data)
