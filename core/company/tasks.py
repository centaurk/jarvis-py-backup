"""Company task creation, assignment, delegation, and history."""

from pathlib import Path
from uuid import uuid4

from core.company.database import connect, database_path, initialize_database


STATUSES = {
    "pending",
    "assigned",
    "in_progress",
    "blocked",
    "review",
    "completed",
    "cancelled",
}

PRIORITIES = {"low", "normal", "high", "critical"}

TRANSITIONS = {
    "pending": {"assigned", "in_progress", "cancelled"},
    "assigned": {"in_progress", "blocked", "review", "cancelled"},
    "in_progress": {"blocked", "review", "completed", "cancelled"},
    "blocked": {"assigned", "in_progress", "cancelled"},
    "review": {"in_progress", "completed", "cancelled"},
    "completed": set(),
    "cancelled": set(),
}


def _path(db_path):
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)
    return path


def _get_task(connection, task_id):
    task = connection.execute(
        "SELECT * FROM tasks WHERE task_id = ?",
        (task_id,),
    ).fetchone()

    if task is None:
        raise ValueError(f"Unknown task: {task_id}")

    return dict(task)


def _record_event(connection, task_id, event_type, actor_role_id=None, details=""):
    connection.execute(
        """
        INSERT INTO task_events
            (task_id, actor_role_id, event_type, details)
        VALUES (?, ?, ?, ?)
        """,
        (task_id, actor_role_id, event_type, details),
    )


def create_task(
    db_path=None,
    *,
    title,
    project_id,
    description="",
    owner_role_id=None,
    assignee_role_id=None,
    priority="normal",
    deadline=None,
    actor_role_id=None,
):
    """Create a company task and record its creation event."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Task title must not be empty.")

    if priority not in PRIORITIES:
        raise ValueError(f"Invalid priority: {priority}")

    path = _path(db_path)
    task_id = uuid4().hex
    status = "assigned" if assignee_role_id else "pending"

    connection = connect(path)
    try:
        with connection:
            connection.execute(
                """
                INSERT INTO tasks (
                    task_id, title, description, project_id,
                    owner_role_id, assignee_role_id, status,
                    priority, deadline
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task_id,
                    title.strip(),
                    description,
                    project_id,
                    owner_role_id,
                    assignee_role_id,
                    status,
                    priority,
                    deadline,
                ),
            )

            _record_event(
                connection,
                task_id,
                "created",
                actor_role_id,
                f"Task created with status {status}.",
            )

        return _get_task(connection, task_id)
    finally:
        connection.close()


def assign_task(task_id, assignee_role_id, db_path=None, *, actor_role_id=None):
    """Assign or reassign a task to an existing organizational role."""
    path = _path(db_path)
    connection = connect(path)

    try:
        with connection:
            task = _get_task(connection, task_id)

            if task["status"] in {"completed", "cancelled"}:
                raise ValueError("Cannot assign a closed task.")

            connection.execute(
                """
                UPDATE tasks
                SET assignee_role_id = ?,
                    status = CASE
                        WHEN status = 'pending' OR status = 'blocked'
                        THEN 'assigned'
                        ELSE status
                    END,
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE task_id = ?
                """,
                (assignee_role_id, task_id),
            )

            _record_event(
                connection,
                task_id,
                "assigned",
                actor_role_id,
                f"Assignee changed to {assignee_role_id}.",
            )

        return _get_task(connection, task_id)
    finally:
        connection.close()


def _record_task_change_events(
    connection,
    task_id,
    task,
    status,
    priority,
    deadline,
    actor_role_id,
):
    """Record audit events for changed task fields."""
    if status is not None and status != task["status"]:
        _record_event(
            connection,
            task_id,
            "status_changed",
            actor_role_id,
            f"{task['status']} -> {status}",
        )

    if priority is not None and priority != task["priority"]:
        _record_event(
            connection,
            task_id,
            "priority_changed",
            actor_role_id,
            f"{task['priority']} -> {priority}",
        )

    if deadline is not None and deadline != task["deadline"]:
        _record_event(
            connection,
            task_id,
            "deadline_changed",
            actor_role_id,
            f"Deadline set to {deadline}.",
        )


def update_task(
    task_id,
    db_path=None,
    *,
    status=None,
    priority=None,
    deadline=None,
    title=None,
    description=None,
    actor_role_id=None,
):
    """Update task details while validating lifecycle transitions."""
    if status is not None and status not in STATUSES:
        raise ValueError(f"Invalid task status: {status}")

    if priority is not None and priority not in PRIORITIES:
        raise ValueError(f"Invalid task priority: {priority}")

    if title is not None and (
        not isinstance(title, str) or not title.strip()
    ):
        raise ValueError("Task title must not be empty.")

    path = _path(db_path)
    connection = connect(path)

    try:
        with connection:
            task = _get_task(connection, task_id)

            if status is not None and status != task["status"]:
                if status not in TRANSITIONS[task["status"]]:
                    raise ValueError(
                        f"Invalid status transition: "
                        f"{task['status']} -> {status}"
                    )

            fields = {
                "status": status,
                "priority": priority,
                "deadline": deadline,
                "title": title.strip() if title is not None else None,
                "description": description,
            }

            updates = {
                key: value
                for key, value in fields.items()
                if value is not None
            }

            if updates:
                assignments = ", ".join(
                    f"{column} = ?" for column in updates
                )
                values = list(updates.values())
                values.extend([task_id])

                connection.execute(
                    f"""
                    UPDATE tasks
                    SET {assignments},
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE task_id = ?
                    """,
                    values,
                )

            _record_task_change_events(
                connection,
                task_id,
                task,
                status,
                priority,
                deadline,
                actor_role_id,
            )

        return _get_task(connection, task_id)
    finally:
        connection.close()


def list_tasks(
    db_path=None,
    *,
    project_id=None,
    status=None,
    priority=None,
    owner_role_id=None,
    assignee_role_id=None,
):
    """List company tasks with optional exact-match filters."""
    if status is not None and status not in STATUSES:
        raise ValueError(f"Invalid task status: {status}")

    if priority is not None and priority not in PRIORITIES:
        raise ValueError(f"Invalid task priority: {priority}")

    filters = {
        "project_id": project_id,
        "status": status,
        "priority": priority,
        "owner_role_id": owner_role_id,
        "assignee_role_id": assignee_role_id,
    }

    conditions = []
    values = []

    for column, value in filters.items():
        if value is not None:
            conditions.append(f"{column} = ?")
            values.append(value)

    query = "SELECT * FROM tasks"

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY created_at, task_id"

    connection = connect(_path(db_path))
    try:
        return [
            dict(row)
            for row in connection.execute(query, values).fetchall()
        ]
    finally:
        connection.close()


def delegate_task(
    task_id,
    to_role_id,
    db_path=None,
    *,
    context="",
    from_role_id=None,
):
    """Reassign a task and create its handoff atomically."""
    path = _path(db_path)
    handoff_id = uuid4().hex

    connection = connect(path)
    try:
        with connection:
            task = _get_task(connection, task_id)

            if task["status"] in {"completed", "cancelled"}:
                raise ValueError("Cannot delegate a closed task.")

            recipient = connection.execute(
                "SELECT 1 FROM roles WHERE role_id = ?",
                (to_role_id,),
            ).fetchone()

            if recipient is None:
                raise ValueError(f"Unknown destination role: {to_role_id}")

            sender = (
                from_role_id
                if from_role_id is not None
                else task["assignee_role_id"] or task["owner_role_id"]
            )

            connection.execute(
                """
                UPDATE tasks
                SET assignee_role_id = ?,
                    status = 'assigned',
                    updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE task_id = ?
                """,
                (to_role_id, task_id),
            )

            connection.execute(
                """
                INSERT INTO handoffs (
                    handoff_id, task_id, from_role_id,
                    to_role_id, context, status
                )
                VALUES (?, ?, ?, ?, ?, 'pending')
                """,
                (handoff_id, task_id, sender, to_role_id, context),
            )

            _record_event(
                connection,
                task_id,
                "delegated",
                sender,
                f"Delegated to {to_role_id}.",
            )

        handoff = connection.execute(
            "SELECT * FROM handoffs WHERE handoff_id = ?",
            (handoff_id,),
        ).fetchone()

        return dict(handoff)
    finally:
        connection.close()
