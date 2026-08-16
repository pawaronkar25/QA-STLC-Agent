# STLC Orchestrator

Read this skill before running any STLC phase. It defines phase order, artifact paths, validation rules, and traceability constraints for the qa-stlc-agent pipeline.

## When to use

Use this orchestrator when starting or continuing STLC work for a Jira issue. Confirm the issue key, identify which phase is next from existing artifacts under `data/stories/<ISSUE_KEY>/`, then open **only that phase's** `skills.md` in its subfolder for detailed instructions.

## Prerequisites

- `data/stories/<ISSUE_KEY>/00_user_story.json` must exist (created by `scripts/fetch_jira_story.py`).
- Each later phase requires the previous phase's output file to exist.

## The six phases (in order)

Run these **one at a time**. Do not skip ahead or run multiple phases in a single pass unless the user explicitly asks.

| # | Phase | Purpose |
|---|--------|---------|
| 1 | **Requirement Analysis** | Turn the Jira story into testable requirements, flag ambiguities, and identify risks and dependencies. |
| 2 | **Test Planning** | Define test strategy, scope, types, entry/exit criteria, and resources for the story. |
| 3 | **Test Case Development** | Author test cases and trace them back to requirements. |
| 4 | **Test Environment Setup** | Document environment, prerequisites, configuration, and validation steps needed to execute tests. |
| 5 | **Test Execution** | Record execution results, counts, defects, and notes against the developed test cases. |
| 6 | **Test Closure** | Summarize outcomes, metrics, lessons learned, sign-off recommendation, and remaining open items. |

## Artifact layout and file naming

All artifacts for an issue live under:

```
data/stories/<ISSUE_KEY>/
```

Use zero-padded two-digit prefixes and snake_case phase names:

| File | Pydantic model (`scripts/schema.py`) | Role |
|------|--------------------------------------|------|
| `00_user_story.json` | `UserStory` | Input from Jira (not produced by STLC phases) |
| `01_requirement_analysis.json` | `RequirementAnalysisOutput` | Phase 1 output |
| `02_test_plan.json` | `TestPlanOutput` | Phase 2 output |
| `03_test_cases.json` | `TestCaseDevelopmentOutput` | Phase 3 output |
| `04_test_environment.json` | `TestEnvironmentSetupOutput` | Phase 4 output |
| `05_test_execution.json` | `TestExecutionOutput` | Phase 5 output |
| `06_test_closure.json` | `TestClosureOutput` | Phase 6 output |

### Input / output rule

Each phase:

1. **Reads** the immediately preceding artifact as its primary input (`0N-1_*.json`).
2. **May also consult** `00_user_story.json` and any earlier phase outputs when traceability or context is needed.
3. **Writes** exactly one new file: `0N_<this_phase>.json` for its phase number and name.
4. **Validates** the output against the corresponding Pydantic model in `scripts/schema.py`.
5. **Persists** using `save_story_artifact(issue_key, "<artifact>.json", model)` or `validate_and_save(model_instance, filepath)` from `scripts/schema.py` (indented JSON, schema-validated).

Example: Test Planning reads `01_requirement_analysis.json`, writes `02_test_plan.json` as a `TestPlanOutput`.

Every phase output model includes `source_issue_key` — set it to the Jira issue key so artifacts chain back to the story.

## Traceability and honesty rule

**Do not fabricate** requirements, test cases, environment details, execution results, or metrics that are not supported by:

- the original Jira story (`00_user_story.json`), or
- a prior phase's validated output.

If information is missing, ambiguous, or cannot be inferred safely:

- Record it in an appropriate gap field on the output model (e.g. `warnings` on `UserStory`, `ambiguities_flagged` on `RequirementAnalysisOutput`, `open_items` on `TestClosureOutput`), or add a clearly named list such as `open_questions` only when the phase skill instructs it.
- Prefer an empty list or `null` over invented content.
- State assumptions explicitly in fields designed for that purpose (e.g. `assumptions`, `risks_and_mitigations`) and tie them to a concrete source in the story or a prior artifact.

Never fill gaps with plausible-sounding placeholders. Uncertainty belongs in warnings, ambiguities, or open items — not in silent invention.

## How to run a phase

1. Read this orchestrator to confirm phase order and artifact paths.
2. Open the phase-specific skill (see table below) and follow its domain instructions only for the current phase.
3. Load the required input JSON from `data/stories/<ISSUE_KEY>/`.
4. Produce output that validates against the phase model; save with `validate_and_save`.
5. Stop. Do not start the next phase until the user requests it or the workflow explicitly continues.

## Phase-specific skills (detailed instructions)

Each subfolder contains the domain playbook for that phase alone:

| Phase | Skill path |
|-------|------------|
| Requirement Analysis | `skills/stlc/requirement-analysis/skills.md` |
| Test Planning | `skills/stlc/test-planning/skills.md` |
| Test Case Development | `skills/stlc/test-case-development/skills.md` |
| Test Environment Setup | `skills/stlc/test-environment-setup/skills.md` |
| Test Execution | `skills/stlc/test-execution/skills.md` |
| Test Closure | `skills/stlc/test-closure/skills.md` |

The orchestrator defines **what** runs and **where** artifacts go; each phase skill defines **how** to perform that phase's QA work.
