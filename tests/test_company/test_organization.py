from core.company.database import connect, initialize_database
from core.company.organization import seed_organization


EXPECTED_ROLES = {
    "ceo",
    "cfo",
    "coo",
    "cto",
    "cmo",
    "hod_jarvis",
    "hod_pinterest",
    "hod_spotify",
    "hod_workstation",
    "project_manager",
    "specialist",
}

EXPECTED_PROJECTS = {
    "jarvis_py",
    "pinterest",
    "spotify",
    "workstation",
}


def test_seed_creates_all_eleven_roles_and_four_projects(tmp_path):
    db_path = tmp_path / "company.db"
    initialize_database(db_path)

    seed_organization(db_path)

    connection = connect(db_path)
    try:
        roles = {
            row["role_id"]
            for row in connection.execute("SELECT role_id FROM roles")
        }
        projects = {
            row["project_id"]
            for row in connection.execute("SELECT project_id FROM projects")
        }

        assert roles == EXPECTED_ROLES
        assert projects == EXPECTED_PROJECTS
    finally:
        connection.close()


def test_seed_is_idempotent(tmp_path):
    db_path = tmp_path / "company.db"
    initialize_database(db_path)

    seed_organization(db_path)
    seed_organization(db_path)
    seed_organization(db_path)

    connection = connect(db_path)
    try:
        assert connection.execute(
            "SELECT COUNT(*) FROM roles"
        ).fetchone()[0] == 11

        assert connection.execute(
            "SELECT COUNT(*) FROM projects"
        ).fetchone()[0] == 4
    finally:
        connection.close()


def test_seed_does_not_overwrite_existing_project_details(tmp_path):
    db_path = tmp_path / "company.db"
    initialize_database(db_path)

    connection = connect(db_path)
    try:
        connection.execute(
            """
            INSERT INTO projects (project_id, name, description)
            VALUES (?, ?, ?)
            """,
            ("jarvis_py", "JARVIS-PY", "Founder-maintained description"),
        )
        connection.commit()
    finally:
        connection.close()

    seed_organization(db_path)

    connection = connect(db_path)
    try:
        project = connection.execute(
            """
            SELECT description
            FROM projects
            WHERE project_id = 'jarvis_py'
            """
        ).fetchone()

        assert project["description"] == "Founder-maintained description"
    finally:
        connection.close()
