import pytest

from core.company.database import connect, initialize_database
from core.company.organization import seed_organization
from core.company.tasks import (
    assign_task,
    create_task,
    delegate_task,
    list_tasks,
    update_task,
)


@pytest.fixture
def company_db(tmp_path):
    path = tmp_path / "company.db"
    initialize_database(path)
    seed_organization(path)
    return path


def test_create_task_records_initial_event(company_db):
    task = create_task(
        company_db,
        title="Implement database foundation",
        project_id="jarvis_py",
        owner_role_id="hod_jarvis",
        assignee_role_id="specialist",
        priority="high",
    )

    assert task["title"] == "Implement database foundation"
    assert task["status"] == "assigned"
    assert task["priority"] == "high"

    connection = connect(company_db)
    try:
        events = connection.execute(
            "SELECT event_type FROM task_events WHERE task_id = ?",
            (task["task_id"],),
        ).fetchall()

        assert [row["event_type"] for row in events] == ["created"]
    finally:
        connection.close()


def test_create_task_rejects_invalid_priority(company_db):
    with pytest.raises(ValueError):
        create_task(
            company_db,
            title="Invalid priority task",
            project_id="jarvis_py",
            priority="urgent",
        )


def test_assign_task_changes_assignee_and_records_event(company_db):
    task = create_task(
        company_db,
        title="Write tests",
        project_id="jarvis_py",
        owner_role_id="hod_jarvis",
    )

    updated = assign_task(
        task["task_id"],
        "specialist",
        company_db,
        actor_role_id="hod_jarvis",
    )

    assert updated["assignee_role_id"] == "specialist"
    assert updated["status"] == "assigned"

    connection = connect(company_db)
    try:
        event = connection.execute(
            """
            SELECT event_type, actor_role_id
            FROM task_events
            WHERE task_id = ?
            ORDER BY event_id DESC
            LIMIT 1
            """,
            (task["task_id"],),
        ).fetchone()

        assert event["event_type"] == "assigned"
        assert event["actor_role_id"] == "hod_jarvis"
    finally:
        connection.close()


def test_update_task_records_status_transition(company_db):
    task = create_task(
        company_db,
        title="Implement task service",
        project_id="jarvis_py",
    )

    updated = update_task(
        task["task_id"],
        company_db,
        status="in_progress",
        actor_role_id="hod_jarvis",
    )

    assert updated["status"] == "in_progress"


def test_update_task_rejects_invalid_status_transition(company_db):
    task = create_task(
        company_db,
        title="Complete a task",
        project_id="jarvis_py",
    )

    with pytest.raises(ValueError):
        update_task(
            task["task_id"],
            company_db,
            status="completed",
        )


def test_list_tasks_filters_by_project_status_and_priority(company_db):
    create_task(
        company_db,
        title="High priority",
        project_id="jarvis_py",
        priority="high",
    )
    create_task(
        company_db,
        title="Normal priority",
        project_id="jarvis_py",
    )
    create_task(
        company_db,
        title="Pinterest task",
        project_id="pinterest",
        priority="high",
    )

    tasks = list_tasks(
        company_db,
        project_id="jarvis_py",
        status="pending",
        priority="high",
    )

    assert len(tasks) == 1
    assert tasks[0]["title"] == "High priority"


def test_delegate_task_updates_assignee_and_creates_handoff(company_db):
    task = create_task(
        company_db,
        title="Research local database options",
        project_id="jarvis_py",
        owner_role_id="hod_jarvis",
        assignee_role_id="hod_jarvis",
    )

    handoff = delegate_task(
        task["task_id"],
        "specialist",
        company_db,
        context="Research standard-library SQLite options.",
        from_role_id="hod_jarvis",
    )

    tasks = list_tasks(company_db, project_id="jarvis_py")
    delegated = next(row for row in tasks if row["task_id"] == task["task_id"])

    assert delegated["assignee_role_id"] == "specialist"
    assert handoff["to_role_id"] == "specialist"
    assert handoff["from_role_id"] == "hod_jarvis"
    assert handoff["status"] == "pending"


def test_failed_delegation_does_not_change_task(company_db):
    task = create_task(
        company_db,
        title="Keep ownership intact",
        project_id="jarvis_py",
        assignee_role_id="hod_jarvis",
    )

    with pytest.raises(ValueError):
        delegate_task(
            task["task_id"],
            "unknown_role",
            company_db,
            context="Invalid delegation.",
        )

    tasks = list_tasks(company_db, project_id="jarvis_py")
    unchanged = next(row for row in tasks if row["task_id"] == task["task_id"])

    assert unchanged["assignee_role_id"] == "hod_jarvis"
