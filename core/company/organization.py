"""Seed the company's stable organizational roles and projects."""

from pathlib import Path

from core.company.database import connect, database_path, initialize_database


ROLES = (
    ("ceo", "CEO", "Company-wide coordination, strategy, and priorities."),
    ("cfo", "CFO", "Budget oversight and enforcement of the zero-rupee budget."),
    ("coo", "COO / General Manager", "Operations, coordination, and delivery."),
    ("cto", "CTO", "Technology, architecture, and infrastructure."),
    ("cmo", "CMO", "Marketing, audience growth, and distribution."),
    ("hod_jarvis", "JARVIS-PY HOD", "JARVIS-PY development and revenue launch."),
    ("hod_pinterest", "Pinterest HOD", "Pinterest content and monetization."),
    ("hod_spotify", "Spotify HOD", "Original music production and distribution."),
    ("hod_workstation", "Workstation HOD", "Creator workstation sponsorship campaign."),
    ("project_manager", "Manager / Project Manager", "Cross-project planning and task coordination."),
    ("specialist", "Assistant Manager / Specialist Employee", "Delegated research and specialist execution."),
)

PROJECTS = (
    (
        "jarvis_py",
        "JARVIS-PY and Revenue Launch",
        "Local-first assistant development and revenue-launch workflows.",
    ),
    (
        "pinterest",
        "Pinterest Monetization",
        "Wild Backstory content, fragrance discovery, and affiliate monetization.",
    ),
    (
        "spotify",
        "Spotify Original Music Catalogue",
        "Original melodic electronic music production and distribution.",
    ),
    (
        "workstation",
        "Workstation Sponsorship Campaign",
        "From 2015 to Next-Gen — The Creator Lab.",
    ),
)


def seed_organization(db_path=None):
    """Insert the standard roles and projects without overwriting existing data."""
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)

    connection = connect(path)
    try:
        with connection:
            connection.executemany(
                """
                INSERT INTO roles (role_id, name, description)
                VALUES (?, ?, ?)
                ON CONFLICT(role_id) DO NOTHING
                """,
                ROLES,
            )

            connection.executemany(
                """
                INSERT INTO projects (project_id, name, description)
                VALUES (?, ?, ?)
                ON CONFLICT(project_id) DO NOTHING
                """,
                PROJECTS,
            )
    finally:
        connection.close()

    return {"roles": len(ROLES), "projects": len(PROJECTS)}
