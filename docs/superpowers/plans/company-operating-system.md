# Company Operating System — Implementation Plan

Date: 2026-12-25
Specification: docs/superpowers/specs/company-operating-system-design.md
Status: Ready for implementation

## Working-tree safety

- Preserve the existing local-workstation-setup branch.
- Preserve all existing modified and untracked files.
- Do not reset, clean, stash, stage, or commit existing work.
- Keep runtime company data out of Git.
- Create a new checkpoint before implementation changes.
- Do not replace existing reminder or personal-memory systems.

## Phase 2A — SQLite foundation

1. Inspect the existing path and JSON utility interfaces only where needed.
2. Add tests for database location, initialization, migrations, foreign keys,
   transactions, and rollback.
3. Implement core/company/database.py and schema.py.
4. Add a versioned migration mechanism.
5. Add repository primitives with parameterized SQL.
6. Verify repeated initialization is safe.
7. Run focused tests and lint.

Completion: database initializes in user_data_dir()/data/company/company.db;
schema version is recorded; transaction and migration tests pass.

## Phase 2B — Organization and projects

1. Add tests for the 11 expected roles and four projects.
2. Implement organization/project seeding.
3. Make seeding idempotent and safe on repeated startup.
4. Preserve stable role and project identifiers.
5. Test role/project lookup and relationships.

Completion: all 11 roles and four projects exist exactly once after repeated
seeding.

## Phase 2C — Tasks and delegation

1. Define task status and priority validation.
2. Add task creation, assignment, update, and filtering tests.
3. Implement task repository and service operations.
4. Record every important task transition in task_events.
5. Implement delegation and handoff records.
6. Test invalid transitions and missing references.

Completion: task ownership, assignees, deadlines, delegation, status, and
history behave deterministically.

## Phase 2D — Company knowledge

1. Add tests for memory and decision persistence.
2. Implement project-scoped memory entries.
3. Implement decision records with rationale and provenance.
4. Implement handoff context retrieval.
5. Keep company knowledge independent of personal memory and document RAG.

Completion: company knowledge survives restarts and can be retrieved by
project and category.

## Phase 2E — Governance and audit

1. Add tests for approval creation and decision recording.
2. Implement explicit approval states and decision history.
3. Implement audit events for consequential company operations.
4. Enforce the zero-budget policy.
5. Require founder approval for external or irreversible actions.
6. Ensure approval recording never triggers the external action itself.

Completion: governance is enforced by application services, not merely
described in prompts.

## Phase 2F — JARVIS integration

1. Add deterministic company tools.
2. Test tool schemas, validation, execution, and failure behavior.
3. Register built-ins through the existing tool loader.
4. Initialize company services during application startup.
5. Keep initialization lightweight and avoid model loading.
6. Verify normal assistant routing, reminders, and shutdown behavior.
7. Run the full test suite and lint.

Completion: company operations are accessible through JARVIS without
regressing existing functionality.

## Validation commands

Focused tests:
.venv\Scripts\python.exe -m pytest tests/test_company -q

Full tests:
.venv\Scripts\python.exe -m pytest

Targeted lint:
.venv\Scripts\flake8.exe core/company tests/test_company

Full project lint, retaining the known pre-existing E402 exception:
.venv\Scripts\flake8.exe --extend-ignore=E402 core config app.py tests

Diff validation:
git diff --check

## Execution rules

- Work in small, testable implementation units within each phase.
- Prefer one consolidated command block per meaningful milestone.
- Do not install dependencies unless a demonstrated requirement exists.
- Do not benchmark or install another LLM.
- Do not commit or push unless explicitly requested.
- If a test or script fails, inspect the resulting state before retrying.
- Update this plan only when implementation reveals a necessary design change.
