# Test Case Development (Phase 3)

Expand each prioritized test scenario from the test plan into detailed, executable test cases. Maintain traceability to scenario IDs and requirement IDs. Flag scenarios that cannot be made concrete — do not guess missing details.

Read `skills/stlc/skills.md` for pipeline rules and artifact naming.

## Input

```
data/stories/<ISSUE_KEY>/02_test_plan.json
```

Load as `TestPlanOutput` (`scripts/schema.py`).

Parse the **Prioritized test scenarios** table from `test_strategy` (markdown table with `SCN-*` IDs and `REQ-*` columns). Also use `test_scope`, `test_types`, and `entry_criteria` for context.

Optionally consult `01_requirement_analysis.json` for requirement wording when steps need precision.

## Output

```
data/stories/<ISSUE_KEY>/03_test_cases.json
```

Build `TestCaseDevelopmentOutput` and save with `validate_and_save` from `scripts/schema.py`.

| Field | Purpose |
|-------|---------|
| `source_issue_key` | Same as `TestPlanOutput.source_issue_key` |
| `test_cases` | Detailed cases (`TestCase`) |
| `traceability_matrix` | Each `REQ-*` mapped to `TC-*` ids |
| `coverage_summary` | Brief narrative: coverage achieved, gaps, blocked work |
| `automation_candidates` | `TC-*` ids suitable for automation (stable, repeatable) |
| `blocked_scenarios` | `SCN-*` ids that could not become concrete test cases, with reason |

## TestCase fields

Each test case must populate every field on `TestCase`:

| Field | Guidance |
|-------|----------|
| `test_case_id` | Sequential: `TC-001`, `TC-002`, … |
| `scenario_id` | Source scenario from the plan: `SCN-*` (required) |
| `title` | Short, action-oriented name |
| `preconditions` | System state, data, roles, and setup before step 1 |
| `steps` | Numbered, imperative actions (one action per step) |
| `expected_result` | Observable outcome after the steps |
| `priority` | Align with scenario priority: `P1`, `P2`, or `P3` |
| `case_type` | One of: `positive`, `negative`, `edge` |
| `requirement_ids` | One or more `REQ-*` from the source scenario (required) |

### Case types

- **positive** — valid inputs / happy path; confirms expected behavior
- **negative** — invalid input, unauthorized access, or error handling
- **edge** — boundary values, empty/null, limits, concurrency, or rare conditions suggested by requirements or risks

Derive type from intent; one scenario often becomes multiple cases (e.g. one positive + one negative).

## Step-by-step workflow

### 1. Extract scenarios from the test plan

From `test_strategy`, read every row in the prioritized scenarios table:

- `SCN-*` → `scenario_id` on each produced test case
- `REQ-*` column → `requirement_ids` (split on commas; trim whitespace)
- Priority column → default `priority` for cases from that scenario

If the table is missing or unparsable, do not invent scenarios — record the problem in `blocked_scenarios` and `coverage_summary`, and stop with a minimal valid output.

### 2. Expand scenarios into test cases

For each `SCN-*`:

1. Decide how many cases are needed to cover the scenario intent (positive, negative, edge as applicable).
2. Write **concrete** steps and expected results — specific enough that another tester could execute without guessing.
3. Set `scenario_id` to the parent `SCN-*` on every case.
4. Copy `requirement_ids` from the scenario row; narrow to the subset each case actually verifies if one scenario spans multiple requirements.

Rules:

- Steps must be actionable (“Click …”, “Send POST …”, “Enter …”) not vague (“Test login”).
- Expected results must be verifiable (“User sees error ‘Invalid password’”, “API returns 401”).
- Pull wording from `01_requirement_analysis.json` when available; do not contradict Phase 1.
- Do not duplicate identical cases under different IDs.

### 3. Block scenarios instead of guessing

If a scenario **cannot** be turned into a concrete test case because information is missing (e.g. undefined error message, unknown URL, ambiguous acceptance criteria, unresolved Phase 1 ambiguity):

- Do **not** fabricate steps, data, or expected results.
- Add an entry to `blocked_scenarios`, e.g. `"SCN-003: Cannot define negative path — error message not specified in requirements"`.
- Mention it in `coverage_summary`.
- Skip creating placeholder test cases for that scenario.

Partial expansion is allowed: if one scenario supports a positive case but not a negative case, write the positive case and block only the missing negative coverage in `blocked_scenarios`.

### 4. Build the traceability matrix

Populate `traceability_matrix` with one entry per `REQ-*` that appears in any test case:

```json
{ "requirement_id": "REQ-001", "test_case_ids": ["TC-001", "TC-004"] }
```

Every in-scope requirement from the test plan scenarios should appear unless blocked; gaps must be explained in `coverage_summary`.

### 5. Automation candidates

List `test_case_id` values in `automation_candidates` when cases are:

- Stable (not blocked on unresolved ambiguities)
- Repeatable without manual one-off setup
- Good fits for API or UI automation per `test_types` in the plan

Do not list blocked or incomplete cases.

### 6. Coverage summary

Write a short `coverage_summary`:

- Count of scenarios expanded vs blocked
- Requirement coverage (all REQ covered / gaps)
- Reference `blocked_scenarios` and any plan items deferred

### 7. Validate and save

1. Set `source_issue_key` from the test plan.
2. Validate as `TestCaseDevelopmentOutput`.
3. Save to `data/stories/<ISSUE_KEY>/03_test_cases.json` via `validate_and_save`.

## Out of scope for this phase

Do **not**:

- Execute tests or record pass/fail (Phase 5)
- Define environment provisioning steps (Phase 4) — preconditions may *reference* environment needs but not full setup runbooks
- Add scenarios or requirements not present in the test plan / requirement analysis
- Guess missing behavior to unblock a scenario

## Quality checklist

- [ ] Every test case has `test_case_id`, `scenario_id`, `case_type`, and non-empty `requirement_ids`
- [ ] Each `SCN-*` from the plan is either represented by at least one test case or listed in `blocked_scenarios`
- [ ] Steps and expected results are concrete and executable
- [ ] `traceability_matrix` links each covered `REQ-*` to one or more `TC-*`
- [ ] Blocked scenarios document **why**, not invented workarounds
- [ ] Output validates as `TestCaseDevelopmentOutput` and saves to `03_test_cases.json`
