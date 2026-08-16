# Test Environment Setup (Phase 4)

Document the environment, configuration, test data, and prerequisites needed to execute the test cases from Phase 3. Infer needs from preconditions and steps — list external dependencies explicitly as **prerequisites**, not hidden assumptions.

Read `skills/stlc/skills.md` for pipeline rules and traceability constraints.

## Input

```
data/stories/<ISSUE_KEY>/03_test_cases.json
```

Load as `TestCaseDevelopmentOutput` (`scripts/schema.py`).

Also consult when helpful:

- `02_test_plan.json` — `test_types` (UI vs API vs integration), entry criteria, resource hints
- `01_requirement_analysis.json` — `dependencies`, `risk_areas`
- `00_user_story.json` — components, labels, linked issues (environment clues only; do not invent infra)

Skip or note cases listed in `blocked_scenarios` — they may not be executable until gaps are resolved.

## Output

```
data/stories/<ISSUE_KEY>/04_test_environment.json
```

Build `TestEnvironmentSetupOutput` and save with `validate_and_save` from `scripts/schema.py`.

| Field | Purpose |
|-------|---------|
| `source_issue_key` | Same as `TestCaseDevelopmentOutput.source_issue_key` |
| `environment_name` | Target env label (e.g. `staging`, `QA`, `local-dev`) — use `unknown` only if not inferable, and explain in prerequisites |
| `environment_url` | Base URL or entry point if known from cases/story; otherwise `null` |
| `setup_steps` | Ordered actions to prepare the environment before execution |
| `prerequisites` | **Hard dependencies** that must exist before setup (external systems, access, builds) |
| `configuration_details` | Structured config: feature flags, endpoints, roles, browser/device matrix, mock toggles |
| `test_data_requirements` | Accounts, fixtures, seed data, files, API keys (names/roles — not real secrets) |
| `validation_checklist` | Smoke checks confirming the environment is ready to run P1 cases |

## Step-by-step workflow

### 1. Analyze test cases for environment signals

Review every executable `test_case` (`TC-*` not tied solely to blocked scenarios):

- **Preconditions** — roles, logged-in state, data already present, feature enabled
- **Steps** — URLs, APIs, UI surfaces, third-party calls, file uploads, devices
- **case_type** — negative/edge cases may need special data or error-injection setup
- **requirement_ids** / **scenario_id** — group shared setup across cases

Derive needs such as:

| Signal in cases | Document under |
|-----------------|----------------|
| Login / roles / permissions | `test_data_requirements` (test accounts), `configuration_details` (roles) |
| Specific API base path | `environment_url`, `configuration_details` (endpoints) |
| Feature toggles | `configuration_details.feature_flags` |
| Third-party or unavailable service | `prerequisites` + `configuration_details` (mocks/stubs) |
| UI flows | `configuration_details.browser_device_matrix` |
| Timing, queues, webhooks | `prerequisites`, `setup_steps` |
| Seed DB / catalog state | `test_data_requirements`, `setup_steps` |

Do not copy test steps into setup steps verbatim — setup steps describe **environment preparation**, not test execution.

### 2. Infer test data requirements

List concrete data needs implied by cases, e.g.:

- Test user accounts (standard user, admin, unauthorized user)
- Payment test cards / sandbox merchants (only if cases reference payment)
- Feature-specific records (orders, projects, tickets) with required state
- Files or payloads referenced in steps
- Cleanup or isolation needs between runs

Use generic placeholders (`test-user@example.com`, `ROLE_QA_ADMIN`) — **never** invent or embed real credentials, tokens, or production URLs.

If a case requires data that steps do not define, do not guess values — add a prerequisite: `"Test data for TC-00N undefined in test case — needs BA/dev input"`.

### 3. Configuration details (`configuration_details`)

Use a JSON-friendly dict. Include keys only when supported by the cases or plan, for example:

```json
{
  "feature_flags": { "new_checkout_flow": "enabled" },
  "api_endpoints": { "base": "https://staging.example.com/api" },
  "mocks": ["payment-gateway", "email-service"],
  "browser_device_matrix": [
    "Chrome (latest) — desktop",
    "Safari (latest) — mobile"
  ],
  "roles_required": ["qa_tester", "org_admin"]
}
```

**Browser/device matrix** — include when `test_types` or case steps imply UI; omit when API-only.

**API mocks** — list when cases depend on external systems or prerequisites mention staging gaps; tie to case IDs in setup steps or prerequisites text.

Do not add flags, endpoints, or devices with no basis in artifacts.

### 4. Prerequisites vs assumptions

**Prerequisites** are explicit, verifiable dependencies **before** setup can succeed. Examples:

- Staging API available and reachable
- QA build `>= 1.2.3` deployed to staging
- VPN or network access to internal services
- Mock server running for payment provider
- Jira-linked dependency `PROJ-99` deployed (from story `linked_issues` / requirement `dependencies`)
- Test accounts provisioned by identity team

Rules:

- If something is an **external dependency**, it belongs in `prerequisites`, not buried in prose.
- Do **not** state prerequisites as facts unless inferred from story, plan, or cases (e.g. “staging API” when steps hit `/api/` on a staging host).
- If likely needed but **not evidenced**, add a prerequisite prefixed with `"TBD — confirm with team:"` rather than assuming it exists.
- Do not duplicate the same item as both a silent assumption and a setup step — pick prerequisites for “must already be true” and setup_steps for “actions QA performs”.

### 5. Setup steps

Ordered list to prepare the environment:

1. Verify prerequisites (or stop and escalate)
2. Configure flags / env vars / mocks
3. Load or reset test data
4. Validate baseline application state

Reference affected `TC-*` ids where setup is case-specific (e.g. `"Seed expired subscription for TC-007"`).

### 6. Validation checklist

Short, runnable checks before Phase 5 execution, e.g.:

- Health endpoint returns 200
- Test user can log in
- Feature flag state matches `configuration_details`
- Mock service responds to probe request
- P1 test cases have required data present

Each item should be observable — not “environment feels ready”.

### 7. Handle blocked cases and gaps

- Cases under `blocked_scenarios` may not need environment detail until unblocked.
- If environment cannot be defined because cases lack URLs, accounts, or system names, record gaps in:
  - `prerequisites` (what must be clarified)
  - `validation_checklist` (blocked until resolved)
- Do not fabricate environment URLs or integrations to unblock execution.

### 8. Validate and save

1. Set `source_issue_key` from Phase 3.
2. Validate as `TestEnvironmentSetupOutput`.
3. Save to `data/stories/<ISSUE_KEY>/04_test_environment.json` via `validate_and_save`.

## Out of scope for this phase

Do **not**:

- Execute test cases or record pass/fail (Phase 5)
- Change test cases or add new requirements
- Store secrets, API tokens, or passwords in the JSON artifact
- Assume staging/production exists without evidence from cases or story context

## Quality checklist

- [ ] Environment needs are inferred from `test_cases` preconditions and steps
- [ ] Test accounts, flags, mocks, and browser/device matrix documented where UI/API cases require them
- [ ] External dependencies are listed in `prerequisites`, not as unstated assumptions
- [ ] `test_data_requirements` use placeholders, not real credentials
- [ ] `validation_checklist` confirms readiness for P1 execution
- [ ] Output validates as `TestEnvironmentSetupOutput` and saves to `04_test_environment.json`
- [ ] No test execution results were recorded
