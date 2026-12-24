"""Company handoff inbox and lifecycle management."""

from pathlib import Path

from core.company.database import connect, database_path, initialize_database


def _path(db_path):
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)
    return path


def get_handoff(handoff_id, db_path=None):
    """Retrieve a handoff by its stable identifier."""
    connection = connect(_path(db_path))
    try:
        row = connection.execute(
            "SELECT * FROM handoffs WHERE handoff_id = ?",
            (handoff_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Unknown handoff: {handoff_id}")
        return dict(row)
    finally:
        connection.close()


def list_handoffs(
    db_path=None,
    *,
    to_role_id=None,
    from_role_id=None,
    task_id=None,
    status=None,
    limit=100,
):
    """List handoffs with optional recipient, sender, task and status filters."""
    allowed = {"pending", "accepted", "completed", "rejected"}
    if status is not None and status not in allowed:
        raise ValueError(f"Invalid handoff status: {status}")
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    filters = {
        "to_role_id": to_role_id,
        "from_role_id": from_role_id,
        "task_id": task_id,
        "status": status,
    }
    conditions = []
    values = []
    for column, value in filters.items():
        if value is not None:
            conditions.append(f"{column} = ?")
            values.append(value)

    sql = "SELECT * FROM handoffs"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY created_at DESC, handoff_id LIMIT ?"
    values.append(limit)

    connection = connect(_path(db_path))
    try:
        return [
            dict(row)
            for row in connection.execute(sql, values).fetchall()
        ]
    finally:
        connection.close()


def _transition(handoff_id, db_path, expected, new_status, outcome=None):
    """Apply one permitted handoff transition atomically."""
    connection = connect(_path(db_path))
    try:
        with connection:
            row = connection.execute(
                "SELECT * FROM handoffs WHERE handoff_id = ?",
                (handoff_id,),
            ).fetchone()
            if row is None:
                raise ValueError(f"Unknown handoff: {handoff_id}")
            if row["status"] not in expected:
                raise ValueError(
                    f"Cannot change handoff from {row['status']} "
                    f"to {new_status}."
                )

            if outcome is None:
                connection.execute(
                    """
                    UPDATE handoffs
                    SET status = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE handoff_id = ?
                    """,
                    (new_status, handoff_id),
                )
            else:
                connection.execute(
                    """
                    UPDATE handoffs
                    SET status = ?, outcome = ?,
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE handoff_id = ?
                    """,
                    (new_status, outcome, handoff_id),
                )

        return get_handoff(handoff_id, db_path)
    finally:
        connection.close()


def accept_handoff(handoff_id, db_path=None):
    """Accept a pending handoff."""
    return _transition(
        handoff_id, db_path, {"pending"}, "accepted"
    )


def reject_handoff(handoff_id, db_path=None, *, outcome=""):
    """Reject a pending handoff and record the reason."""
    return _transition(
        handoff_id, db_path, {"pending"}, "rejected", outcome
    )


def complete_handoff(handoff_id, db_path=None, *, outcome=""):
    """Complete an accepted handoff and record its outcome."""
    return _transition(
        handoff_id, db_path, {"accepted"}, "completed", outcome
    )
