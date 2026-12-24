import pytest

from core.company.database import initialize_database
from core.company.organization import seed_organization


@pytest.fixture
def company_db(tmp_path):
    path = tmp_path / "company.db"
    initialize_database(path)
    seed_organization(path)
    return path


def test_company_memory_create_search_and_update(company_db):
    from core.company.memory import (
        create_memory,
        search_memory,
        update_memory,
    )

    entry = create_memory(
        company_db,
        category="operational",
        content="Keep the workstation campaign at zero cost.",
        project_id="workstation",
        source="founder",
    )

    assert entry["project_id"] == "workstation"
    assert entry["source"] == "founder"

    results = search_memory(
        company_db,
        "workstation",
        project_id="workstation",
    )
    assert len(results) == 1
    assert results[0]["memory_id"] == entry["memory_id"]

    updated = update_memory(
        entry["memory_id"],
        company_db,
        content="Permanent hardware contributions are preferred.",
    )
    assert updated["content"] == "Permanent hardware contributions are preferred."
    assert updated["category"] == "operational"


def test_memory_search_filters_project_and_category(company_db):
    from core.company.memory import create_memory, search_memory

    create_memory(
        company_db,
        category="preference",
        content="Use original music.",
        project_id="spotify",
    )
    create_memory(
        company_db,
        category="preference",
        content="Use original fragrance content.",
        project_id="pinterest",
    )

    results = search_memory(
        company_db,
        "original",
        project_id="spotify",
        category="preference",
    )
    assert len(results) == 1
    assert results[0]["project_id"] == "spotify"


def test_memory_rejects_empty_content(company_db):
    from core.company.memory import create_memory

    with pytest.raises(ValueError):
        create_memory(company_db, category="note", content="  ")


def test_decision_create_and_retrieve(company_db):
    from core.company.decisions import (
        create_decision,
        get_decision,
        list_decisions,
    )

    decision = create_decision(
        company_db,
        title="Keep operations local-first",
        rationale="The workstation has limited resources and the budget is zero.",
        project_id="jarvis_py",
        decided_by_role_id="ceo",
        source="founder",
    )

    retrieved = get_decision(decision["decision_id"], company_db)
    assert retrieved["title"] == decision["title"]
    assert retrieved["rationale"] == decision["rationale"]

    results = list_decisions(company_db, project_id="jarvis_py")
    assert len(results) == 1


def test_decision_requires_title_and_rationale(company_db):
    from core.company.decisions import create_decision

    with pytest.raises(ValueError):
        create_decision(company_db, title=" ", rationale="Reason")

    with pytest.raises(ValueError):
        create_decision(company_db, title="Decision", rationale=" ")


def test_handoff_lifecycle(company_db):
    from core.company.handoffs import (
        accept_handoff,
        complete_handoff,
        get_handoff,
        list_handoffs,
    )
    from core.company.tasks import create_task, delegate_task

    task = create_task(
        company_db,
        title="Prepare project research",
        project_id="jarvis_py",
        assignee_role_id="hod_jarvis",
    )
    handoff = delegate_task(
        task["task_id"],
        "specialist",
        company_db,
        context="Research the available options.",
    )

    assert handoff["status"] == "pending"

    accepted = accept_handoff(handoff["handoff_id"], company_db)
    assert accepted["status"] == "accepted"

    completed = complete_handoff(
        handoff["handoff_id"],
        company_db,
        outcome="Research completed and findings documented.",
    )
    assert completed["status"] == "completed"
    assert "Research completed" in completed["outcome"]

    retrieved = get_handoff(handoff["handoff_id"], company_db)
    assert retrieved["status"] == "completed"

    results = list_handoffs(
        company_db,
        to_role_id="specialist",
        status="completed",
    )
    assert len(results) == 1


def test_handoff_rejection_is_recorded(company_db):
    from core.company.handoffs import reject_handoff
    from core.company.tasks import create_task, delegate_task

    task = create_task(
        company_db,
        title="Optional research",
        project_id="jarvis_py",
        assignee_role_id="hod_jarvis",
    )
    handoff = delegate_task(
        task["task_id"],
        "specialist",
        company_db,
    )

    rejected = reject_handoff(
        handoff["handoff_id"],
        company_db,
        outcome="Insufficient context.",
    )

    assert rejected["status"] == "rejected"
    assert rejected["outcome"] == "Insufficient context."


def test_closed_handoff_cannot_be_accepted_again(company_db):
    from core.company.handoffs import accept_handoff, reject_handoff
    from core.company.tasks import create_task, delegate_task

    task = create_task(
        company_db,
        title="Research task",
        project_id="jarvis_py",
        assignee_role_id="hod_jarvis",
    )
    handoff = delegate_task(
        task["task_id"],
        "specialist",
        company_db,
    )
    reject_handoff(handoff["handoff_id"], company_db)

    with pytest.raises(ValueError):
        accept_handoff(handoff["handoff_id"], company_db)


def test_unknown_handoff_raises_value_error(company_db):
    from core.company.handoffs import get_handoff

    with pytest.raises(ValueError):
        get_handoff("does-not-exist", company_db)
