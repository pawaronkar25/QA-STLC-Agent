# Test Planning (Phase 2)

Define how the story will be tested: scope boundaries, test levels, entry/exit criteria, and a **prioritized list of test scenarios** (not full test cases). Every scenario must trace to requirement IDs from Phase 1.

Read `skills/stlc/skills.md` for pipeline rules and traceability constraints.

## Input

```
data/stories/<ISSUE_KEY>/01_requirement_analysis.json
```

Load as `RequirementAnalysisOutput` (`scripts/schema.py`).

Also consult `00_user_story.json` when you need original wording or Jira context; do not override Phase 1 analysis without noting why in `risks_and_mitigations`.

## Output

```
data/stories/<ISSUE_KEY>/02_test_plan.json
```

Build a `TestPlanOutput` and save with `validate_and_save` from `scripts/schema.py`.

| Field | Purpose |
|-------|---------|
| `source_issue_key` | Same as `RequirementAnalysisOutput.source_issue_key` |
| `test_strategy` | Overall approach **and** the prioritized test scenario list (see format below) |
| `test_scope` | What is in scope and explicitly out of scope for this test effort |
| `test_types` | Test levels needed (e.g. functional, API, integration, regression, smoke, UAT) |
| `entry_criteria` | Conditions that must be met before testing starts |
| `exit_criteria` | Conditions that define testing is complete for this story |
| `resource_requirements` | People, tools, data, or access needed (not scenario text) |
| `schedule_estimate` | Rough effort/timeline if inferable; otherwise `null` |
| `risks_and_mitigations` | Testing risks from Phase 1 `risk_areas` / `ambiguities_flagged`, with mitigations |

## Step-by-step workflow

### 1. Load requirement analysis

Read:

- `testable_requirements` — primary source for scenario coverage
- `risk_areas` — drive extra scenarios and priority
- `ambiguities_flagged` — may block or defer scenarios; reflect in entry criteria or risks
- `dependencies` — often become entry criteria or environment prerequisites
- `out_of_scope` — fold into `test_scope` (out)
- `assumptions` — do not treat as confirmed; note in risks if they affect the plan

Every scenario must map to at least one `requirement_id` from Phase 1 (e.g. `REQ-001`). Do not create scenarios for requirements that do not exist.

### 2. Define scope (`test_scope`)

Write two clear sections:

**In scope** — behaviors and requirement IDs covered by this plan, derived from `testable_requirements` minus items explicitly deferred.

**Out of scope** — carry forward Phase 1 `out_of_scope`, plus anything in the story you are intentionally not testing in this cycle (with reason). Do not silently drop requirements; if a requirement is not covered by any scenario, say so in out-of-scope or in `risks_and_mitigations`.

### 3. Select test levels (`test_types`)

Choose applicable levels based on the story and risks. Examples:

- **functional** — user-visible behavior, UI flows
- **API** — REST/GraphQL contracts, payloads, status codes
- **integration** — handoffs between components or third parties
- **regression** — existing behavior that could break
- **smoke** — minimal path to confirm build/deploy sanity
- **security** — authz/authn, input validation (when `risk_areas` suggest it)
- **performance** — only when requirements or risks explicitly imply it

List only levels you actually need; justify unusual levels in `test_strategy` prose.

### 4. Entry and exit criteria

**Entry criteria** — concrete, checkable conditions, e.g.:

- Requirement analysis artifact exists and is reviewed
- Required environments/access available (from `dependencies`)
- Ambiguities on P1 scenarios resolved or explicitly accepted
- Test data available
- Build/deployment containing the change is identifiable

**Exit criteria** — e.g.:

- All P1 (and agreed P2) scenarios executed or formally deferred with reason
- No open Sev-1/Sev-2 defects against in-scope requirements (or waivers documented)
- Traceability: every in-scope `REQ-*` is covered by at least one scenario
- Known ambiguities from Phase 1 reflected in results or open items

Do not invent project-wide policy; derive from the story, requirements, and risks. Flag generic criteria as assumptions in `risks_and_mitigations` if the story does not support them.

### 5. Prioritized test scenarios (not test cases)

Scenarios are **short, intent-level** descriptions of *what* to verify — not step-by-step scripts. Full test cases are Phase 3.

Record them in `test_strategy` using this structure:

```markdown
## Approach
<1–3 sentences: overall testing approach for this story>

## Prioritized test scenarios

| Priority | Scenario ID | Scenario | Requirement IDs | Notes |
|----------|-------------|----------|-------------------|-------|
| P1 | SCN-001 | <what to verify> | REQ-001, REQ-002 | <risk, ambiguity, or edge driver> |
| P2 | SCN-002 | ... | REQ-003 | ... |
```

Rules:

- Assign sequential IDs: `SCN-001`, `SCN-002`, …
- **Priority**: `P1` (must run), `P2` (should run), `P3` (nice to have / time permitting)
- **Requirement IDs**: comma-separated `REQ-*` from Phase 1 only — **required on every scenario**
- Derive scenarios from `testable_requirements`; add scenarios for `risk_areas` even when requirements are thin (still link closest `REQ-*` or note in Notes)
- Higher priority for payment, auth, data loss, security, and ambiguous areas flagged in Phase 1
- One scenario may cover multiple requirements; one requirement may appear in multiple scenarios
- Do **not** include detailed steps, test data values, or expected results tables — those belong in Test Case Development

### 6. Coverage check

Before saving:

- Each **in-scope** `REQ-*` from Phase 1 appears in at least one scenario row (unless explicitly excluded in `test_scope` with reason)
- Scenarios with no requirement ID are not allowed
- Scenarios are not full test cases (no Given/When/Then step lists)

If a requirement is untestable as analyzed, do not fabricate coverage — record the gap in `risks_and_mitigations`.

### 7. Resources, schedule, and risks

- **resource_requirements** — testers, environments, tools, mocks, accounts (from `dependencies` and scenario needs)
- **schedule_estimate** — rough sizing if inferable from scenario count and types; otherwise `null`
- **risks_and_mitigations** — testing-specific risks (unresolved ambiguities, env dependencies, missing AC, high-risk areas) each with a mitigation or deferral note

### 8. Validate and save

1. Set `source_issue_key` to match Phase 1.
2. Validate as `TestPlanOutput`.
3. Save to `data/stories/<ISSUE_KEY>/02_test_plan.json` via `validate_and_save`.

## Out of scope for this phase

Do **not**:

- Write full test cases with steps and expected results (Phase 3)
- Define environment setup procedures (Phase 4)
- Execute tests or record results (Phase 5)
- Add requirements not present in `01_requirement_analysis.json`

## Quality checklist

- [ ] `test_scope` clearly separates in-scope vs out-of-scope
- [ ] `test_types` lists only relevant test levels
- [ ] Entry and exit criteria are specific and checkable
- [ ] Scenario table lives in `test_strategy` with `SCN-*` IDs and `REQ-*` on every row
- [ ] P1 scenarios cover critical requirements and `risk_areas`
- [ ] Output validates as `TestPlanOutput` and saves to `02_test_plan.json`
- [ ] No full test cases were written
