# Requirement Analysis (Phase 1)

Perform requirement analysis for a single Jira user story. Transform story text into discrete, testable requirements, surface gaps and ambiguities, and identify risks — **without** writing test cases, test plans, or environment details (those belong to later phases).

Read `skills/stlc/skills.md` first for pipeline order, traceability rules, and artifact naming.

## Input

```
data/stories/<ISSUE_KEY>/00_user_story.json
```

Load and parse as `UserStory` (`scripts/schema.py`).

## Output

```
data/stories/<ISSUE_KEY>/01_requirement_analysis.json
```

Build a `RequirementAnalysisOutput` instance and persist with `validate_and_save` from `scripts/schema.py`.

| Field | Purpose |
|-------|---------|
| `source_issue_key` | Same as `UserStory.issue_key` |
| `testable_requirements` | Numbered, discrete requirements (`TestableRequirement`) |
| `ambiguities_flagged` | Vague, conflicting, or untestable items — do not silently resolve |
| `risk_areas` | Elevated-risk themes inferred from the story |
| `assumptions` | Explicit assumptions you had to make (keep minimal; prefer flagging ambiguity) |
| `out_of_scope` | Clearly excluded behavior noted in or implied by the story |
| `dependencies` | Other stories, systems, teams, or data the work relies on |

### `TestableRequirement` fields

- `requirement_id` — stable ID, e.g. `REQ-001`, `REQ-002`, …
- `description` — one clear, verifiable statement of expected behavior
- `source` — where it came from: `acceptance_criteria`, `description`, `summary`, `comment`, `subtask`, etc.
- `testability_notes` — optional notes on how to verify, or why verification may be hard

## Step-by-step workflow

### 1. Load the user story

Read `summary`, `description`, and `acceptance_criteria`. Also review `warnings`, `labels`, `components`, `comments`, `subtasks`, and `linked_issues` for context — but **do not** invent requirements that appear only in those fields without tying them to stated story intent.

### 2. Handle missing acceptance criteria

If `acceptance_criteria` is `null`:

- Check `warnings` for `"Acceptance Criteria missing"` (or similar) to confirm the gap was expected at fetch time.
- Derive **candidate** requirements from `description` (and `summary` only when it adds distinct behavior not already in the description).
- For every derived requirement, set `source` to include **`inferred, needs confirmation`** (e.g. `description (inferred, needs confirmation)`).
- Add a entry to `ambiguities_flagged` stating that acceptance criteria were absent and inferred requirements need product/BA confirmation.

Do **not** treat inferred requirements as confirmed acceptance criteria.

### 3. Break the story into discrete, testable requirements

When `acceptance_criteria` is present, parse it into atomic items. Combine with any explicit behavior from `description` that is not duplicated in AC.

Rules:

- One requirement = one verifiable behavior or rule. Split compound sentences (multiple “and” / “or” outcomes) into separate requirements.
- Number sequentially: `REQ-001`, `REQ-002`, …
- Each requirement must be objectively testable in principle (observable outcome, state change, or constraint). If not, still list it but record why in `ambiguities_flagged` and `testability_notes`.
- Set `source` accurately (`acceptance_criteria`, `description`, `summary`, …). Never use `acceptance_criteria` as source for text that only appears in the description.

### 4. Flag ambiguity — do not silently interpret

Add to `ambiguities_flagged` when you encounter:

- Vague language (“fast”, “user-friendly”, “appropriate”, “etc.”) without measurable criteria
- Missing error/edge-case behavior (invalid input, timeouts, permissions denied)
- Conflicts between summary, description, and acceptance criteria
- Requirements that depend on undefined terms or external docs not referenced in the story
- Untestable or subjective acceptance language

Do **not** guess the “intended” meaning and encode it as a confirmed requirement. Either flag the ambiguity or, if you must proceed, document a minimal assumption in `assumptions` **and** keep the original ambiguity in `ambiguities_flagged`.

### 5. Identify risk areas

Populate `risk_areas` based on evidence from `labels`, `components`, and story text. Examples (include only when supported by the story):

- Payment / billing / refunds
- Authentication / authorization / sessions
- Personal or sensitive data (PII, GDPR)
- Data migration or backfill
- Third-party integrations or webhooks
- Performance / load-sensitive paths
- Production configuration or feature flags
- Security boundaries (roles, ACLs)

Cite the trigger briefly in the risk string (e.g. `"Payment flow — component: Billing, AC mentions charge capture"`).

### 6. Capture dependencies and scope boundaries

- **dependencies** — linked issues, subtasks, external systems, or teams mentioned or implied as blockers/prerequisites.
- **out_of_scope** — behavior explicitly excluded in the story or clearly belonging to another issue (e.g. from linked issues).

Only list items traceable to the Jira story content or its linked/subtask metadata.

### 7. Validate and save

1. Construct `RequirementAnalysisOutput` with all fields populated (empty lists where nothing applies).
2. Call `validate_and_save(output, "data/stories/<ISSUE_KEY>/01_requirement_analysis.json")`.
3. Confirm the file validates and `source_issue_key` matches the story.

## Out of scope for this phase

Do **not**:

- Write test cases, test steps, or expected results (Phase 3: Test Case Development)
- Define test strategy, scope, or entry/exit criteria (Phase 2: Test Planning)
- Specify environments, URLs, or setup steps (Phase 4: Test Environment Setup)
- Fabricate requirements, risks, or dependencies with no basis in `00_user_story.json`

## Quality checklist

Before finishing, verify:

- [ ] Every requirement has a unique `REQ-NNN` id and a clear, testable description
- [ ] Inferred requirements (no AC) are marked with `inferred, needs confirmation` in `source`
- [ ] Ambiguities are in `ambiguities_flagged`, not hidden inside requirement wording
- [ ] Risk areas reflect labels, components, or story content — not generic boilerplate
- [ ] Output validates as `RequirementAnalysisOutput` and is saved to `01_requirement_analysis.json`
- [ ] No test cases or test plans were produced
