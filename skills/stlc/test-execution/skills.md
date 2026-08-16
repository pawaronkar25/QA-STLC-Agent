# Test Execution (Phase 5)

Record **actual** test run results for each test case defined in Phase 3, using the environment documented in Phase 4. This artifact is filled in as tests are executed — manually today, or later via automation (Playwright, Robot Framework, etc.).

Read `skills/stlc/skills.md` for pipeline rules and traceability constraints.

## Input

Primary inputs (both required):

```
data/stories/<ISSUE_KEY>/03_test_cases.json
data/stories/<ISSUE_KEY>/04_test_environment.json
```

Load as `TestCaseDevelopmentOutput` and `TestEnvironmentSetupOutput` (`scripts/schema.py`).

Use the environment artifact to confirm prerequisites and validation checklist before executing. Execute only cases that are not blocked in Phase 3 (`blocked_scenarios`).

Optional context: `02_test_plan.json` for priority (P1 first).

## Output

```
data/stories/<ISSUE_KEY>/05_test_execution.json
```

Build `TestExecutionOutput` and save with `validate_and_save` from `scripts/schema.py`.

| Field | Purpose |
|-------|---------|
| `source_issue_key` | Same as prior phases |
| `execution_results` | One entry per executed `TC-*` (`TestExecutionResult`) |
| `pass_count` / `fail_count` / `blocked_count` / `skipped_count` | Counts — must match `execution_results` |
| `defects_found` | Defects discovered during real runs (with case references) |
| `execution_notes` | Run-level notes: build version, env used, blockers, automation tool |
| `executed_by` | Person or system that ran the tests (e.g. name, `"manual"`, `"playwright"`) |

### TestExecutionResult fields

| Field | Guidance |
|-------|----------|
| `test_case_id` | Must match a `TC-*` from Phase 3 |
| `status` | One of: `pass`, `fail`, `blocked`, `skipped` |
| `actual_result` | What actually happened — observed behavior, response, or error |
| `executed_at` | ISO-8601 timestamp when the case was run (real time of execution) |
| `notes` | **Evidence notes**: screenshots paths, log excerpts, HTTP status/body summary, trace IDs, links to CI job — proof of what was observed |

## Real execution only — do not fabricate

**Results must come from real test execution.** The agent must not invent pass/fail outcomes, timestamps, or evidence.

When the agent is assisting this phase:

- If tests have **not** been run, do not produce a completed `05_test_execution.json` with synthetic results.
- Instead, guide the user to run tests (manual or automated), then record outcomes from their input, CI output, or tool reports.
- If partial execution occurred, record only cases that were actually run; leave unrun cases out of `execution_results` or mark explicitly as `skipped` with reason in `notes`.
- **`blocked`** — environment or data not ready despite setup doc; **`skipped`** — deliberately not run (out of scope, time, deferred).

If the user provides execution evidence (notes, screenshots, automation JSON), transcribe faithfully — do not “normalize” a fail into a pass or fill gaps with plausible results.

## Status definitions

| Status | Use when |
|--------|----------|
| `pass` | Actual result matches expected result in the test case |
| `fail` | Actual result differs from expected; log defect in `defects_found` |
| `blocked` | Could not execute (env down, missing data, prerequisite failed) |
| `skipped` | Not executed by decision or scope; document why in `notes` |

## Step-by-step workflow

### 1. Confirm readiness

From `04_test_environment.json`:

- Verify `prerequisites` are met (or record run as blocked at run level in `execution_notes`).
- Run or confirm `validation_checklist` items before counting P1 results.

If validation fails, record affected cases as `blocked` with evidence in `notes` — do not mark them pass or fail without execution.

### 2. Execute test cases

Run cases from `03_test_cases.json`:

- Prefer **P1** cases first (from linked scenario priority).
- Follow each case’s preconditions, steps, and expected result.
- For automation: map tool output (Playwright/Robot Framework) to `TC-*` ids; store job URL or report path in `notes`.

One `TestExecutionResult` per executed `TC-*`. Do not create results for non-existent case ids.

### 3. Record actual results and evidence

For each executed case:

- **`actual_result`** — factual observation (e.g. “Login returned 401”, “Button disabled”, “Message displayed: ‘Invalid email’”).
- **`notes`** — evidence supporting the status (screenshot filename, curl response, stack trace snippet, CI build link). Redact secrets.
- **`executed_at`** — when the run occurred (from test session, not guessed).

On **fail**, describe the deviation clearly enough to open a defect.

### 4. Log defects

Append to `defects_found` (strings), e.g.:

```
"DEF-001 (TC-004): Expected 403 for unauthorized user, got 200 — staging 2026-03-20"
```

Link each defect to at least one `test_case_id`. Do not list defects that were not observed in this run.

### 5. Reconcile counts

Set:

- `pass_count` = results with `status == "pass"`
- `fail_count` = results with `status == "fail"`
- `blocked_count` = results with `status == "blocked"`
- `skipped_count` = results with `status == "skipped"`

Counts must equal the corresponding rows in `execution_results`. Cases never executed should not appear as `pass` or `fail`.

### 6. Run metadata

- **`executed_by`** — human tester name or automation identifier.
- **`execution_notes`** — build/deployment id, `environment_name`, date range, tooling, overall blockers.

### 7. Validate and save

1. Set `source_issue_key`.
2. Validate as `TestExecutionOutput`.
3. Save to `data/stories/<ISSUE_KEY>/05_test_execution.json` via `validate_and_save`.

## Out of scope for this phase

Do **not**:

- Fabricate execution results or evidence
- Modify test cases or environment docs (earlier phases)
- Produce closure / sign-off summary (Phase 6)
- Mark requirements as covered — that is Phase 6 with requirement analysis cross-check

## Quality checklist

- [ ] Every `execution_results` entry maps to a real `TC-*` from Phase 3
- [ ] Status values are only `pass`, `fail`, `blocked`, or `skipped`
- [ ] Failures have `actual_result` and evidence in `notes`
- [ ] `defects_found` references test cases actually run
- [ ] Count fields match `execution_results`
- [ ] Results reflect real execution, not agent-invented outcomes
- [ ] Output validates and saves to `05_test_execution.json`
