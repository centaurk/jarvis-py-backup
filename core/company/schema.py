"""Versioned SQLite schema for the company operating system."""

MIGRATIONS = {
    1: (
        """
        CREATE TABLE roles (
            role_id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE projects (
            project_id TEXT PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active', 'paused', 'completed', 'archived')),
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            updated_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE tasks (
            task_id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            project_id TEXT NOT NULL REFERENCES projects(project_id),
            owner_role_id TEXT REFERENCES roles(role_id),
            assignee_role_id TEXT REFERENCES roles(role_id),
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN (
                    'pending', 'assigned', 'in_progress', 'blocked',
                    'review', 'completed', 'cancelled'
                )),
            priority TEXT NOT NULL DEFAULT 'normal'
                CHECK (priority IN ('low', 'normal', 'high', 'critical')),
            deadline TEXT,
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            updated_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE task_events (
            event_id INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id TEXT NOT NULL REFERENCES tasks(task_id) ON DELETE CASCADE,
            actor_role_id TEXT REFERENCES roles(role_id),
            event_type TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE memory_entries (
            memory_id TEXT PRIMARY KEY,
            project_id TEXT REFERENCES projects(project_id),
            category TEXT NOT NULL,
            content TEXT NOT NULL,
            source TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            updated_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE decisions (
            decision_id TEXT PRIMARY KEY,
            project_id TEXT REFERENCES projects(project_id),
            title TEXT NOT NULL,
            rationale TEXT NOT NULL,
            decided_by_role_id TEXT REFERENCES roles(role_id),
            source TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE handoffs (
            handoff_id TEXT PRIMARY KEY,
            task_id TEXT REFERENCES tasks(task_id),
            from_role_id TEXT REFERENCES roles(role_id),
            to_role_id TEXT NOT NULL REFERENCES roles(role_id),
            context TEXT NOT NULL DEFAULT '',
            outcome TEXT NOT NULL DEFAULT '',
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'accepted', 'completed', 'rejected')),
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            updated_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE approvals (
            approval_id TEXT PRIMARY KEY,
            requested_by_role_id TEXT REFERENCES roles(role_id),
            action_type TEXT NOT NULL,
            action_description TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK (status IN ('pending', 'approved', 'rejected', 'cancelled')),
            rationale TEXT NOT NULL DEFAULT '',
            decided_at TEXT,
            created_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
        )
        """,
        """
        CREATE TABLE agent_runs (
            run_id TEXT PRIMARY KEY,
            role_id TEXT REFERENCES roles(role_id),
            project_id TEXT REFERENCES projects(project_id),
            task_id TEXT REFERENCES tasks(task_id),
            status TEXT NOT NULL DEFAULT 'started'
                CHECK (status IN ('started', 'completed', 'failed', 'cancelled')),
            summary TEXT NOT NULL DEFAULT '',
            started_at TEXT NOT NULL DEFAULT
                (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
            finished_at TEXT
        )
        """,
        "CREATE INDEX idx_tasks_project_status ON tasks(project_id, status)",
        "CREATE INDEX idx_tasks_assignee_status ON tasks(assignee_role_id, status)",
        "CREATE INDEX idx_tasks_priority ON tasks(priority)",
        "CREATE INDEX idx_task_events_task ON task_events(task_id, event_id)",
        "CREATE INDEX idx_memory_project_category ON memory_entries(project_id, category)",
        "CREATE INDEX idx_decisions_project ON decisions(project_id)",
        "CREATE INDEX idx_handoffs_recipient_status ON handoffs(to_role_id, status)",
        "CREATE INDEX idx_approvals_status ON approvals(status)",
        "CREATE INDEX idx_agent_runs_project ON agent_runs(project_id, started_at)",
    ),
}


# Version 2 adds explicit approval provenance and CFO budget review.
MIGRATIONS[2] = (
    "ALTER TABLE approvals ADD COLUMN decided_by_role_id TEXT REFERENCES roles(role_id)",
    "ALTER TABLE approvals ADD COLUMN decision_note TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE approvals ADD COLUMN requested_amount REAL NOT NULL DEFAULT 0 CHECK (requested_amount >= 0)",
    "ALTER TABLE approvals ADD COLUMN currency TEXT NOT NULL DEFAULT 'INR'",
    (
        "ALTER TABLE approvals ADD COLUMN budget_review_status TEXT NOT NULL "
        "DEFAULT 'not_required' CHECK (budget_review_status IN "
        "('not_required', 'pending', 'approved', 'rejected'))"
    ),
    "ALTER TABLE approvals ADD COLUMN budget_reviewed_by_role_id TEXT REFERENCES roles(role_id)",
    "ALTER TABLE approvals ADD COLUMN budget_review_note TEXT NOT NULL DEFAULT ''",
    "ALTER TABLE approvals ADD COLUMN budget_reviewed_at TEXT",
)
