"""Persistent shared company knowledge and project memory."""

from pathlib import Path
from uuid import uuid4

from core.company.database import connect, database_path, initialize_database


def _path(db_path):
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)
    return path


def create_memory(
    db_path=None,
    *,
    category,
    content,
    project_id=None,
    source="",
):
    """Persist a company knowledge entry with provenance."""
    if not isinstance(category, str) or not category.strip():
        raise ValueError("Memory category must not be empty.")
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Memory content must not be empty.")

    path = _path(db_path)
    memory_id = uuid4().hex
    connection = connect(path)
    try:
        with connection:
            connection.execute(
                """
                INSERT INTO memory_entries (
                    memory_id, project_id, category, content, source
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (memory_id, project_id, category.strip(),
                 content.strip(), source),
            )
        row = connection.execute(
            "SELECT * FROM memory_entries WHERE memory_id = ?",
            (memory_id,),
        ).fetchone()
        return dict(row)
    finally:
        connection.close()


def get_memory(memory_id, db_path=None):
    """Retrieve one company memory entry."""
    connection = connect(_path(db_path))
    try:
        row = connection.execute(
            "SELECT * FROM memory_entries WHERE memory_id = ?",
            (memory_id,),
        ).fetchone()
        if row is None:
            raise ValueError(f"Unknown memory entry: {memory_id}")
        return dict(row)
    finally:
        connection.close()


def search_memory(
    db_path=None,
    query="",
    *,
    project_id=None,
    category=None,
    limit=50,
):
    """Search company memory using case-insensitive text matching."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("Limit must be a positive integer.")

    conditions = []
    values = []

    if query:
        conditions.append(
            "(content LIKE ? COLLATE NOCASE OR source LIKE ? COLLATE NOCASE)"
        )
        pattern = f"%{query}%"
        values.extend((pattern, pattern))

    if project_id is not None:
        conditions.append("project_id = ?")
        values.append(project_id)

    if category is not None:
        conditions.append("category = ?")
        values.append(category)

    sql = "SELECT * FROM memory_entries"
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY updated_at DESC, memory_id LIMIT ?"
    values.append(limit)

    connection = connect(_path(db_path))
    try:
        return [
            dict(row)
            for row in connection.execute(sql, values).fetchall()
        ]
    finally:
        connection.close()


def update_memory(
    memory_id,
    db_path=None,
    *,
    category=None,
    content=None,
    source=None,
):
    """Update supplied memory fields without overwriting omitted fields."""
    if category is not None and (
        not isinstance(category, str) or not category.strip()
    ):
        raise ValueError("Memory category must not be empty.")
    if content is not None and (
        not isinstance(content, str) or not content.strip()
    ):
        raise ValueError("Memory content must not be empty.")

    updates = {
        "category": category.strip() if category is not None else None,
        "content": content.strip() if content is not None else None,
        "source": source,
    }
    updates = {key: value for key, value in updates.items()
               if value is not None}

    connection = connect(_path(db_path))
    try:
        with connection:
            exists = connection.execute(
                "SELECT 1 FROM memory_entries WHERE memory_id = ?",
                (memory_id,),
            ).fetchone()
            if exists is None:
                raise ValueError(f"Unknown memory entry: {memory_id}")

            if updates:
                assignments = ", ".join(
                    f"{key} = ?" for key in updates
                )
                values = list(updates.values())
                values.append(memory_id)
                connection.execute(
                    f"""
                    UPDATE memory_entries
                    SET {assignments},
                        updated_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                    WHERE memory_id = ?
                    """,
                    values,
                )
        return get_memory(memory_id, db_path)
    finally:
        connection.close()
