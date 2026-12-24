"""Append-only company decision records and retrieval."""

from pathlib import Path
from uuid import uuid4

from core.company.database import connect, database_path, initialize_database


def _path(db_path):
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)
    return path


def create_decision(
    db_path=None,
    *,
    title,
    rationale,
    project_id=None,
    decided_by_role_id=None,
    source="",
):
    """Record a decision and its rationale."""
    if not isinstance(title, str) or not title.strip():
        raise ValueError("Decision title must not be empty.")
    if not isinstance(rationale, str) or not rationale.strip():
        raise ValueError("Decision rationale must not be empty.")

    path = _path(db_path)
    decision_id = uuid4().hex
    connection = connect(path)
    try:
        with connection:
            connection.execute(
                """
                INSERT INTO decisions (
                    decision_id, project_id, title, rationale,
                    decided_by_role_id, source
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    decision_id,
                    project_id,
                    title.strip(),
                    rationale.strip(),
                    decided_by_role_id,
                    source,
                ),
            )
        row = connection.execute(
            "SELECT * FROM decisions WHERE decision_id = ?",
            (decision_id,),
        ).fetchone()
        return dict(row)
    finally:
        connection.close()


def get_decision(decision_id, db_path=None):
    """Retrieve a decision by its stable identifier."""
    connection = connect(_path(db_path))
    try:
        row = connection.execute(
            "SELECT * FROM decisions WHERE decision_id = ?",
            (decision_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Unknown decision: {decision_id}")
        return dict(row)
    finally:
        connection.close()


def list_decisions(db_path=None, *, project_id=None, limit=100):
    """List decisions, optionally scoped to a project."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    sql = "SELECT * FROM decisions"
    values = []
    if project_id is not None:
        sql += " WHERE project_id = ?"
        values.append(project_id)
    sql += " ORDER BY created_at DESC, decision_id LIMIT ?"
    values.append(limit)

    connection = connect(_path(db_path))
    try:
        return [
            dict(row)
            for row in connection.execute(sql, values).fetchall()
        ]
    finally:
        connection.close()
