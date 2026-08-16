# Test Closure (Phase 6)

Summarize the test effort for the story: execution metrics, requirement coverage against Phase 1, open defects, lessons learned, and a **go / no-go** recommendation with clear reasoning.

Read `skills/stlc/skills.md` for pipeline rules and traceability constraints.

## Canonical artifact filenames

Use **exactly** these filenames for every story under `data/stories/<ISSUE_KEY>/`:

| File | Model (`scripts/schema.py`) |
|------|----------------------------|
| `00_user_story.json` | `UserStory` |
| `01_requirement_analysis.json` | `RequirementAnalysisOutput` |
| `02_test_plan.json` | `TestPlanOutput` |
| `03_test_cases.json` | `TestCaseDevelopmentOutput` |
| `04_test_environment.json` | `TestEnvironmentSetupOutput` |
| `05_test_execution.json` | `TestExecutionOutput` |
| `06_test_closure.json` | `TestClosureOutput` |

Do not use alternate names (e.g. `02_test_planning.json`, `03_test_case_development.json`).

## Input

Primary:

```
data/stories/<ISSUE_KEY>/05_test_execution.json
```

Load as `TestExecutionOutput` (`scripts/schema.py`).

Required for coverage analysis:

```
data/stories/<ISSUE_KEY>/01_requirement_analysis.json
```

Load as `RequirementAnalysisOutput`.

Helpful context (read as needed, do not contradict primary inputs):

- `03_test_cases.json` — traceability matrix, `blocked_scenarios`
- `02_test_plan.json` — exit criteria, in-scope requirements
- `00_user_story.json` — issue key and summary for the report

## Output

```
data/stories/<ISSUE_KEY>/06_test_closure.json
```

Build `TestClosureOutput` and persist with `save_story_artifact(issue_key, "06_test_closure.json", output)` or `validate_and_save` from `scripts/schema.py`. **Always validate against `TestClosureOutput` before considering the phase complete.**

| Field | Purpose |
|-------|---------|
| `source_issue_key` | Same as execution output |
| `test_summary` | Narrative summary of the test cycle for this story |
| `metrics` | `ClosureMetrics` — standardized counts (see below) |
| `lessons_learned` | Process, env, or quality insights from this run |
| `sign_off_recommendation` | `GO`, `NO-GO`, or `GO WITH CONDITIONS` plus concise reasoning |
| `open_items` | Open defects, blocked cases, unresolved ambiguities, deferred tests |
| `artifacts_delivered` | Paths using canonical filenames listed above |

## ClosureMetrics (required shape)

Populate `metrics` as a `ClosureMetrics` instance with **all** fields — use `0` or `{}` when not applicable so every closure has identical shape:

| Field | Description |
|-------|-------------|
| `total_planned_test_cases` | From Phase 3 test case count |
| `total_executed` | Rows in `execution_results` |
| `pass_count` / `fail_count` / `blocked_count` / `skipped_count` | Must match Phase 5 |
| `pass_rate_executed` | `pass_count / total_executed` or `null` if none executed |
| `defect_count` | Length of `defects_found` |
| `p1_test_cases_planned` / `p1_test_cases_executed` | P1 subset counts |
| `requirements_total` | Count from Phase 1 `testable_requirements` |
| `requirements_passed` / `requirements_failed` / `requirements_not_run` / `requirements_blocked` | Derived from coverage |
| `requirements_inferred` | Count of Phase 1 requirements whose `source` contains `inferred, needs confirmation`; use `0` when none |
| `requirement_coverage` | Map each `REQ-*` to `passed`, `failed`, `not_run`, or `blocked_no_test_case` |

## Step-by-step workflow

### 1. Gather execution facts

From `05_test_execution.json`, use only **recorded** data:

- `pass_count`, `fail_count`, `blocked_count`, `skipped_count`
- `execution_results` per `TC-*`
- `defects_found`
- `execution_notes`, `executed_by`

Do not inflate pass rates or assume unrun cases passed. If execution is incomplete, the closure must reflect that.

### 2. Compute and record metrics

Fill every `ClosureMetrics` field from artifacts. Do not add ad-hoc keys outside the model.

### 3. Requirement coverage (cross-reference Phase 1)

Using `01_requirement_analysis.json` (`testable_requirements`) and Phase 3 `traceability_matrix` + Phase 5 results:

For each `REQ-*`:

- Identify linked `TC-*` ids from traceability.
- Determine coverage status:
  - **passed** — at least one linked case executed with `pass`
  - **failed** — linked case(s) executed with `fail`
  - **not_run** — blocked, skipped, or no execution record
  - **blocked_no_test_case** — requirement had no mapped cases (Phase 3 gap)

Requirements with Phase 1 `inferred, needs confirmation` source that never passed testing should appear in `open_items`.

Do not mark a requirement passed unless a linked test **actually passed** in Phase 5.

### 4. Open defects and open items

- Carry forward `defects_found` from execution into `open_items` unless the user confirms fixed.
- Add `blocked_scenarios` from Phase 3 if still blocked.
- Add unresolved `ambiguities_flagged` from Phase 1 if they affected testing.
- Add deferred P2/P3 cases not executed if material to release.

Each `open_items` entry should be actionable and traceable (REQ, TC, or DEF reference).

### 5. Write test summary

`test_summary` should briefly cover:

- Story tested (`source_issue_key`, summary from `00_user_story.json` if available)
- Scope of execution (how many cases run vs planned)
- Key failures and defects
- Requirement coverage headline
- Environment / execution method (`executed_by`, notes from Phase 5)

Factual tone — no marketing language.

### 6. Lessons learned

List specific, useful items (empty list if none). Only include lessons supported by artifacts or execution notes.

### 7. Go / no-go recommendation

Set `sign_off_recommendation` to **GO**, **NO-GO**, or **GO WITH CONDITIONS** with reasoning in the same string.

Base the recommendation on `02_test_plan.json` exit criteria when present; do not invent org-wide release policy.

### 8. Artifacts delivered

List **all seven** canonical paths that exist for the issue:

```
data/stories/<ISSUE_KEY>/00_user_story.json
data/stories/<ISSUE_KEY>/01_requirement_analysis.json
data/stories/<ISSUE_KEY>/02_test_plan.json
data/stories/<ISSUE_KEY>/03_test_cases.json
data/stories/<ISSUE_KEY>/04_test_environment.json
data/stories/<ISSUE_KEY>/05_test_execution.json
data/stories/<ISSUE_KEY>/06_test_closure.json
```

### 9. Validate and save

1. Set `source_issue_key`.
2. Validate as `TestClosureOutput` (including nested `ClosureMetrics`).
3. Save to `data/stories/<ISSUE_KEY>/06_test_closure.json` via `save_story_artifact` or `validate_and_save`.

## Out of scope for this phase

Do **not**:

- Fabricate execution results if Phase 5 is missing or empty — recommend completing execution first
- Change prior phase artifacts
- Close defects in Jira (document only unless a separate update script is used)

## Quality checklist

- [ ] `metrics` is a complete `ClosureMetrics` instance (including `requirements_inferred`)
- [ ] Metrics match `05_test_execution.json` counts
- [ ] Requirement coverage cross-references `01_requirement_analysis.json` and Phase 3 traceability
- [ ] `artifacts_delivered` uses canonical filenames only
- [ ] `sign_off_recommendation` states GO / NO-GO / GO WITH CONDITIONS and reasoning
- [ ] Output validates and saves to `06_test_closure.json`
