# Company Operating System — Design Specification

Date: 2026-12-25
Status: Approved for implementation
Project: JARVIS-PY

## 1. Objective

Build a local-first company operating system inside JARVIS-PY to coordinate
four projects through 11 software-defined organizational roles.

The system must provide shared company state, task ownership, delegation,
project coordination, institutional memory, decision records, handoffs,
approval gates, and auditable execution history.

It must operate within the existing Windows-first workstation constraints,
use free local infrastructure, and preserve existing JARVIS functionality.

## 2. Organizational structure

The 11 roles are:

1. CEO — company-wide coordination and priorities.
2. CFO — budget oversight and zero-budget enforcement.
3. COO / General Manager — operations and delivery.
4. CTO — technology and infrastructure.
5. CMO — marketing and growth.
6. JARVIS-PY HOD — JARVIS development and revenue launch.
7. Pinterest HOD — Pinterest monetization.
8. Spotify HOD — original music catalogue.
9. Workstation HOD — creator workstation sponsorship campaign.
10. Manager / Project Manager — cross-project task coordination.
11. Assistant Manager / Specialist Employee — delegated execution.

Roles are responsibilities, not separate LLM instances. The system uses one
shared local model service and deterministic application logic wherever
possible.

## 3. Project structure

Seed four projects:

- JARVIS-PY and revenue launch
- Pinterest monetization
- Spotify original music catalogue
- Workstation sponsorship campaign

Project records must support status, ownership, priorities, descriptions,
and future extensible metadata.

## 4. Technical architecture

Create a separate company domain under core/company/.

Use Python standard-library sqlite3. Do not introduce a database server,
cloud dependency, paid API, or heavyweight framework.

Persist the database at:

user_data_dir()/data/company/company.db

Use explicit schema migrations, parameterized SQL, transaction boundaries,
and a repository/service separation.

Proposed modules:

- core/company/__init__.py
- core/company/database.py
- core/company/schema.py
- core/company/repositories.py
- core/company/organization.py
- core/company/tasks.py
- core/company/memory.py
- core/company/handoffs.py
- core/company/approvals.py
- core/company/audit.py
- core/company/services.py

This is an initial structure; keep modules cohesive and avoid unnecessary
abstraction.

## 5. Data model

Initial entities:

- schema_migrations
- roles
- projects
- tasks
- task_events
- memory_entries
- decisions
- handoffs
- approvals
- agent_runs

Requirements:

- Stable identifiers for persisted entities.
- Foreign-key relationships and appropriate indexes.
- Created/updated timestamps in a consistent format.
- Explicit task status and priority values.
- Task ownership and assignee represented separately where appropriate.
- Task history must preserve important state transitions.
- Handoffs must record sender, recipient, task/context, and outcome.
- Approval records must capture requested action, requester, decision,
  decision timestamp, and rationale.
- Memory entries must support project association, category, source, and
  timestamps.
- Decision records must retain rationale and relevant project association.
- Database initialization and seeding must be safe to run repeatedly.

## 6. Task lifecycle

Support:

- Creating tasks.
- Assigning an owner and an assignee.
- Linking tasks to projects.
- Setting priority, deadline, and status.
- Delegating tasks with a recorded handoff.
- Updating task status and recording task events.
- Listing and filtering tasks by project, role, owner, status, and priority.

Initial statuses: pending, assigned, in_progress, blocked, review,
completed, cancelled.

Initial priorities: low, normal, high, critical.

Do not conflate company tasks with the existing reminder-only system under
core/tasks/. Existing reminders must continue to work unchanged.

## 7. Shared company knowledge

Provide separate company memory and decision records.

Company memory is not a replacement for personal facts, profile memory,
or document RAG under core/memory/.

Support recording and retrieving project knowledge, operational notes,
decisions, and handoff context. Preserve source and provenance where known.

## 8. Governance and approval boundaries

The CFO role enforces a zero-rupee operating budget. The system must not
authorize spending, paid subscriptions, purchases, or financial commitments.

Agents may independently research, analyze, draft, organize, plan, and
prepare work.

Founder approval is required before:

- Sending external communications.
- Publishing or distributing content.
- Spending money or entering financial commitments.
- Accepting agreements or sponsorship terms.
- Changing external account settings or credentials.
- Performing destructive or irreversible operations.

Approval records do not themselves execute the requested action.
An approval must be explicit and tied to the specific proposed action.

## 9. Tool and application integration

Expose company capabilities through the existing JARVIS tool registry and
executor. Prefer deterministic tools for company database operations.

Register new built-in modules through the existing loader so packaging can
discover them.

Integrate startup initialization only after the storage layer and services
are independently tested.

Do not modify the existing request lifecycle unnecessarily.

## 10. Security and reliability

- Use parameterized SQL exclusively.
- Validate identifiers, enum values, and required fields.
- Use transactions for multi-record operations.
- Do not store passwords, API keys, or credentials in company memory.
- Do not execute external actions merely because a task exists or is approved.
- Do not silently discard task, decision, approval, or handoff history.
- Avoid automatic destructive cleanup.
- Keep company data in the writable user-data directory.
- Do not commit runtime databases or personal/company operational data.

## 11. Hardware and cost constraints

Target the existing Windows 10 laptop with approximately 8 GB RAM,
Intel i5-4210U, and integrated graphics.

Use the existing Python runtime and local Ollama service. Do not introduce
additional LLM instances, Docker, paid infrastructure, or resource-heavy
services.

The incremental software budget is ₹0.

## 12. Testing requirements

Use TDD: add a failing test before implementing each behavior.

Tests must cover:

- Database creation and migration.
- Foreign-key enforcement and transaction rollback.
- Idempotent organization/project seeding.
- Task creation, assignment, delegation, filtering, and transitions.
- Task event history.
- Memory and decision persistence.
- Handoff creation and retrieval.
- Approval creation and decision recording.
- Budget and external-action governance rules.
- Tool registration and execution.
- Compatibility with existing reminders and personal memory.

Tests must not require a microphone, display, model download, network access,
or external account.

The existing test suite must remain green.

## 13. Acceptance criteria

The milestone is complete when:

1. The company database initializes reliably in the user-data directory.
2. Migrations are versioned and repeatable.
3. All 11 roles and four projects are seeded idempotently.
4. Company tasks can be assigned, delegated, updated, and audited.
5. Company memory, decisions, and handoffs persist correctly.
6. Approval requests and decisions are recorded without automatically
   performing external actions.
7. The CFO zero-budget policy is enforced in company operations.
8. Company tools work through JARVIS's existing registry.
9. Existing personal reminders and memory remain independent.
10. New tests and the complete existing test suite pass.

## 14. Delivery phases

2A — SQLite foundation and migrations.
2B — Organization and project seeding.
2C — Task management and delegation.
2D — Shared company memory, decisions, and handoffs.
2E — Approval workflow, budget governance, and audit history.
2F — JARVIS tool and startup integration.
