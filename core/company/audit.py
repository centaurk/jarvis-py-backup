"""Auditable lifecycle records for company agent runs."""

from pathlib import Path
from uuid import uuid4

from core.company.database import connect, database_path, initialize_database


RUN_STATUSES = {"started", "completed", "failed", "cancelled"}


def _path(db_path=None):
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)
    return path


def _get_run(connection, run_id):
    row = connection.execute(
        "SELECT * FROM agent_runs WHERE run_id = ?",
        (run_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Unknown agent run: {run_id}")
    return dict(row)


def start_agent_run(
    db_path=None,
    *,
    role_id=None,
    project_id=None,
    task_id=None,
    summary="",
):
    """Record the start of an agent run."""
    run_id = uuid4().hex
    connection = connect(_path(db_path))
    try:
        with connection:
            connection.execute(
                """
                INSERT INTO agent_runs (
                    run_id, role_id, project_id, task_id, status, summary
                )
                VALUES (?, ?, ?, ?, 'started', ?)
                """,
                (run_id, role_id, project_id, task_id, summary),
            )
        return _get_run(connection, run_id)
    finally:
        connection.close()


def finish_agent_run(run_id, status, db_path=None, *, summary=None):
    """Finish a run once and preserve its final summary."""
    if status not in RUN_STATUSES - {"started"}:
        raise ValueError(f"Invalid final run status: {status}")

    connection = connect(_path(db_path))
    try:
        with connection:
            run = _get_run(connection, run_id)
            if run["status"] != "started":
                raise ValueError("Only started runs can be finished.")

            connection.execute(
                """
                UPDATE agent_runs
                SET status = ?,
                    summary = ?,
                    finished_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE run_id = ?
                """,
                (
                    status,
                    run["summary"] if summary is None else summary,
                    run_id,
                ),
            )
        return _get_run(connection, run_id)
    finally:
        connection.close()


def get_agent_run(run_id, db_path=None):
    connection = connect(_path(db_path))
    try:
        return _get_run(connection, run_id)
    finally:
        connection.close()


def list_agent_runs(
    db_path=None,
    *,
    role_id=None,
    project_id=None,
    task_id=None,
    status=None,
):
    if status is not None and status not in RUN_STATUSES:
        raise ValueError(f"Invalid run status: {status}")

    filters = {
        "role_id": role_id,
        "project_id": project_id,
        "task_id": task_id,
        "status": status,
    }
    conditions = []
    values = []
    for column, value in filters.items():
        if value is not None:
            conditions.append(f"{column} = ?")
            values.append(value)

    query = "SELECT * FROM agent_runs"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY started_at, run_id"

    connection = connect(_path(db_path))
    try:
        return [
            dict(row)
            for row in connection.execute(query, values).fetchall()
        ]
    finally:
        connection.close()
