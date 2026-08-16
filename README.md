# 🧪 QA STLC Agent

> An AI-assisted **Software Testing Life Cycle (STLC)** pipeline built for [Cursor](https://cursor.com). Pull a user story from Jira, walk it through six structured phases, validate every artifact — and optionally sync test cases and results to **Zephyr Scale**, with nothing written back to a shared tool without your explicit say-so.

---

## ✨ What this does

```
Jira story (PROJ-123)
      │
      ▼
🐍 Python fetch script ──> data/stories/PROJ-123/00_user_story.json
      │
      ▼
📋 Requirement Analysis  ──> 01_requirement_analysis.json
      │
      ▼
🗺️  Test Planning          ──> 02_test_plan.json
      │
      ▼
📝 Test Case Development  ──> 03_test_cases.json
      │  (optional, user-approved: push to Zephyr Scale ☁️)
      ▼
🖥️  Test Environment Setup ──> 04_test_environment.json
      │
      ▼
▶️  Test Execution          ──> 05_test_execution.json
      │  (optional, user-approved: push results to Zephyr Scale ☁️)
      │  (optional, for fun: run automation candidates via Playwright MCP 🎭)
      ▼
🏁 Test Closure             ──> 06_test_closure.json
```

Each phase is a Cursor **skill** (`skills/stlc/<phase>/skills.md`) that reads the previous phase's JSON, produces the next phase's JSON, and validates against a **Pydantic** schema (`scripts/schema.py`) so the pipeline never silently drifts in shape.

Every phase is instructed to **flag missing or ambiguous information** rather than invent it — this matters most when a Jira story has no Acceptance Criteria. See `data/stories/PROJ-456` for an example run against an incomplete story.

---

## 📁 Project structure

```
qa-stlc-agent/
├── scripts/
│   ├── jira_client.py              # Jira REST API v3 auth + requests
│   ├── fetch_jira_story.py         # Jira → 00_user_story.json
│   ├── schema.py                   # Pydantic contracts for every phase
│   ├── save_stlc_artifact.py       # Validate + save any phase artifact
│   ├── validate_story_artifacts.py # Validate all 7 files for an issue key
│   ├── zephyr_client.py            # Zephyr Scale REST API v2 auth + requests
│   ├── push_test_cases_to_zephyr.py
│   └── push_results_to_zephyr.py
├── data/
│   ├── stories/<ISSUE_KEY>/        # Per-story pipeline artifacts
│   └── schemas/
├── skills/stlc/
│   ├── skills.md                   # Orchestrator — pins canonical filenames
│   ├── requirement-analysis/skills.md
│   ├── test-planning/skills.md
│   ├── test-case-development/skills.md
│   ├── test-environment-setup/skills.md
│   ├── test-execution/skills.md
│   └── test-closure/skills.md
├── .cursor/rules/stlc-workflow.mdc # Tool-use rules for the Cursor agent
├── .env.example
├── requirements.txt
└── README.md
```

---

## 🚀 Setup

### 1️⃣ Install dependencies

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2️⃣ Configure credentials

```bash
cp .env.example .env
```

Fill in `.env`:

| Variable | Where to get it |
|---|---|
| `JIRA_BASE_URL` | Your Atlassian site URL (e.g. `https://your-company.atlassian.net`) |
| `JIRA_EMAIL` | Your Atlassian account email |
| `JIRA_API_TOKEN` | Atlassian account → **Security** → [API tokens](https://id.atlassian.com/manage-profile/security/api-tokens) |
| `ACCEPTANCE_CRITERIA_FIELD_ID` | `GET /rest/api/3/field` on your instance — find the custom field ID for Acceptance Criteria |
| `ZEPHYR_API_TOKEN` | Zephyr Scale → **Settings** → API Access Tokens *(separate from your Jira token)* |
| `ZEPHYR_BASE_URL` | `https://api.zephyrscale.smartbear.com/v2` |

> 🔒 `.env` is gitignored. Credentials are read only by the Python scripts — the Cursor agent is instructed **never** to read `.env` or construct API calls inline (see `.cursor/rules/stlc-workflow.mdc`).

### 3️⃣ Fetch a story

```bash
python scripts/fetch_jira_story.py PROJ-123
```

Writes `data/stories/PROJ-123/00_user_story.json`.

---

## 🔄 Running the STLC pipeline

In Cursor, ask the agent to run a phase — for example:

> *"Run Requirement Analysis for PROJ-123"*

The agent reads `skills/stlc/skills.md` for the phase sequence and canonical filenames, then the specific phase's `skills.md` for domain instructions. Each phase validates its own output before considering itself done.

### 📦 Sample stories (included fixtures)

| Story | What it exercises |
|---|---|
| **`PROJ-123`** | Rich Acceptance Criteria — full happy / negative / edge-case path |
| **`PROJ-456`** | Missing Acceptance Criteria — *"flag ambiguity, don't fabricate"* path |

Comparing the two is a good sanity check that the pipeline behaves differently on incomplete input rather than confidently guessing.

### ✅ Validate artifacts

```bash
python scripts/validate_story_artifacts.py PROJ-123
```

Checks all seven JSON files for an issue key against their Pydantic schemas.

---

## ☁️ Pushing to Zephyr Scale *(opt-in only)*

Test cases and results can sync to Zephyr Scale — but **nothing is pushed automatically.** The agent is explicitly instructed never to run these scripts on its own initiative, even right after finishing a phase. It will only mention that a push is available and wait for you to ask.

Both scripts **default to a dry run** (no API calls):

```bash
# 👀 Shows what would be created — makes no API calls
python scripts/push_test_cases_to_zephyr.py PROJ-123

# ✅ Actually pushes
python scripts/push_test_cases_to_zephyr.py PROJ-123 --yes
```

```bash
python scripts/push_results_to_zephyr.py PROJ-123          # dry run
python scripts/push_results_to_zephyr.py PROJ-123 --yes    # actually pushes
```

**Idempotent pushes** — re-running against a story that's already been pushed updates existing Zephyr records instead of creating duplicates (tracked via `zephyr_test_case_key` / `zephyr_execution_key` fields written back into the local JSON).

`push_results_to_zephyr.py` **refuses to run** if `05_test_execution.json` has no real execution results, so placeholder / unexecuted data can never land in Zephyr.

---

## 🎭 Bonus: live browser execution with Playwright MCP

Purely for fun / exploration — during **Test Execution**, cases marked as `automation_candidates` in `03_test_cases.json` can be run against a real browser via [Playwright MCP](https://github.com/microsoft/playwright-mcp) instead of manually.

**Add it to Cursor:**

```bash
claude mcp add playwright npx @playwright/mcp@latest
```

Or via **Cursor Settings → MCP → Add new MCP Server**, command: `npx @playwright/mcp@latest`

Then ask the agent:

> *"Execute TC-001 for PROJ-123 using Playwright MCP"*

It'll navigate to the staging URL from `04_test_environment.json`, walk through the test case steps, and record the resulting accessibility snapshot as evidence in `05_test_execution.json` — not just a bare pass/fail.

A nice way to watch the pipeline actually click through **"Save for Later"** in a live browser instead of imagining what would happen. Exploratory only — not a replacement for a committed Playwright Test suite in CI.

---

## 🧭 Design principles

| Principle | What it means |
|---|---|
| **Deterministic I/O, LLM-quality content** | Fetching, writing, and pushing data is always Python; reasoning about requirements / tests / results is always the LLM via skills. |
| **Flag, don't fabricate** | Every phase records missing information as a warning or open question rather than inventing a plausible-sounding answer. |
| **JSON is the contract** | Artifacts are validated against `scripts/schema.py` so no phase can silently drift in shape. |
| **Explicit confirmation** | Nothing writes to a shared tool (Jira, Zephyr) without explicit, per-action user confirmation. |

---

## 📄 License

*(add your license here)*
