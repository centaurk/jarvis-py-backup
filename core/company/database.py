"""SQLite connection and migration management."""

import sqlite3
from pathlib import Path

from core.paths import user_data_dir
from core.company.schema import MIGRATIONS


def database_path():
    """Return the default writable company database path."""
    return (
        Path(user_data_dir())
        / "data"
        / "company"
        / "company.db"
    )


def connect(db_path=None):
    """Open a configured SQLite connection."""
    path = Path(db_path) if db_path is not None else database_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(str(path), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")

    return connection


def initialize_database(db_path=None):
    """Create the database and apply any unapplied schema migrations."""
    path = Path(db_path) if db_path is not None else database_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    connection = connect(path)

    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL DEFAULT
                    (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
            )
            """
        )
        connection.commit()

        applied = {
            row["version"]
            for row in connection.execute(
                "SELECT version FROM schema_migrations"
            )
        }

        for version, statements in sorted(MIGRATIONS.items()):
            if version in applied:
                continue

            connection.execute("BEGIN IMMEDIATE")
            try:
                for statement in statements:
                    connection.execute(statement)

                connection.execute(
                    "INSERT INTO schema_migrations (version) VALUES (?)",
                    (version,),
                )
                connection.commit()
            except Exception:
                connection.rollback()
                raise

        return path
    finally:
        connection.close()
