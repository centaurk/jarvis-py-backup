from pathlib import Path

import pytest

from core.company.database import (
    connect,
    database_path,
    initialize_database,
)
from core.paths import user_data_dir


def test_database_path_uses_company_data_directory():
    expected = (
        Path(user_data_dir())
        / "data"
        / "company"
        / "company.db"
    )

    assert database_path() == expected


def test_initialize_creates_database_and_all_foundation_tables(tmp_path):
    db_path = tmp_path / "company.db"

    result = initialize_database(db_path)

    assert result == db_path
    assert db_path.is_file()

    connection = connect(db_path)
    try:
        tables = {
            row["name"]
            for row in connection.execute(
                """
                SELECT name
                FROM sqlite_master
                WHERE type = 'table'
                """
            )
        }

        expected = {
            "schema_migrations",
            "roles",
            "projects",
            "tasks",
            "task_events",
            "memory_entries",
            "decisions",
            "handoffs",
            "approvals",
            "agent_runs",
        }

        assert expected.issubset(tables)
    finally:
        connection.close()


def test_connection_enforces_foreign_keys(tmp_path):
    db_path = tmp_path / "company.db"
    initialize_database(db_path)

    connection = connect(db_path)
    try:
        assert connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0] == 1

        with pytest.raises(Exception):
            connection.execute(
                """
                INSERT INTO tasks (task_id, title, project_id)
                VALUES ('task-invalid', 'Invalid task', 'missing-project')
                """
            )
    finally:
        connection.close()


def test_repeated_initialization_is_idempotent(tmp_path):
    db_path = tmp_path / "company.db"

    initialize_database(db_path)

    connection = connect(db_path)
    try:
        connection.execute(
            """
            INSERT INTO projects (project_id, name)
            VALUES ('jarvis', 'JARVIS-PY')
            """
        )
        connection.commit()
    finally:
        connection.close()

    initialize_database(db_path)

    connection = connect(db_path)
    try:
        project = connection.execute(
            "SELECT name FROM projects WHERE project_id = 'jarvis'"
        ).fetchone()

        migrations = connection.execute(
            "SELECT COUNT(*) AS total FROM schema_migrations"
        ).fetchone()["total"]

        assert project["name"] == "JARVIS-PY"
        assert migrations == 2
    finally:
        connection.close()


def test_connection_context_rolls_back_failed_transaction(tmp_path):
    db_path = tmp_path / "company.db"
    initialize_database(db_path)

    connection = connect(db_path)
    try:
        with pytest.raises(RuntimeError):
            with connection:
                connection.execute(
                    """
                    INSERT INTO projects (project_id, name)
                    VALUES ('rollback-test', 'Temporary project')
                    """
                )
                raise RuntimeError("Force rollback")

        result = connection.execute(
            """
            SELECT project_id
            FROM projects
            WHERE project_id = 'rollback-test'
            """
        ).fetchone()

        assert result is None
    finally:
        connection.close()
