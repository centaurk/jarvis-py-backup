import pytest

from core.company.database import connect, initialize_database
from core.company.organization import seed_organization
from core.company.approvals import (
    cancel_approval,
    decide_approval,
    get_approval,
    list_approvals,
    request_approval,
    review_budget,
)
from core.company.governance import evaluate_action, requires_founder_approval
from core.company.audit import (
    finish_agent_run,
    get_agent_run,
    list_agent_runs,
    start_agent_run,
)


@pytest.fixture
def company_db(tmp_path):
    path = tmp_path / "company.db"
    initialize_database(path)
    seed_organization(path)
    return path


def test_migration_two_adds_approval_provenance_columns(company_db):
    connection = connect(company_db)
    try:
        columns = {
            row["name"]
            for row in connection.execute("PRAGMA table_info(approvals)")
        }
        assert {
            "decided_by_role_id",
            "decision_note",
            "requested_amount",
            "currency",
            "budget_review_status",
            "budget_reviewed_by_role_id",
            "budget_review_note",
            "budget_reviewed_at",
        } <= columns
        versions = [
            row["version"]
            for row in connection.execute(
                "SELECT version FROM schema_migrations ORDER BY version"
            )
        ]
        assert versions == [1, 2]
    finally:
        connection.close()


def test_request_and_founder_approval_lifecycle(company_db):
    request = request_approval(
        company_db,
        action_type="external_send",
        action_description="Send sponsor outreach email",
        requested_by_role_id="cmo",
        rationale="Founder review required.",
    )
    assert request["status"] == "pending"

    approved = decide_approval(
        request["approval_id"],
        "approved",
        company_db,
        decided_by_role_id="ceo",
        note="Reviewed and approved.",
    )
    assert approved["status"] == "approved"
    assert approved["decided_by_role_id"] == "ceo"
    assert approved["decision_note"] == "Reviewed and approved."
    assert approved["decided_at"] is not None


def test_non_founder_cannot_decide_approval(company_db):
    request = request_approval(
        company_db,
        action_type="publishing",
        action_description="Publish campaign content",
    )
    with pytest.raises(ValueError):
        decide_approval(
            request["approval_id"],
            "approved",
            company_db,
            decided_by_role_id="cfo",
        )
    assert get_approval(request["approval_id"], company_db)["status"] == "pending"


def test_approval_cannot_be_decided_twice(company_db):
    request = request_approval(
        company_db,
        action_type="agreement",
        action_description="Sign agreement",
    )
    decide_approval(
        request["approval_id"],
        "rejected",
        company_db,
        decided_by_role_id="ceo",
    )
    with pytest.raises(ValueError):
        decide_approval(
            request["approval_id"],
            "approved",
            company_db,
            decided_by_role_id="ceo",
        )


def test_list_and_cancel_approvals(company_db):
    request = request_approval(
        company_db,
        action_type="account_change",
        action_description="Change account settings",
    )
    assert len(list_approvals(company_db, status="pending")) == 1
    cancelled = cancel_approval(request["approval_id"], company_db)
    assert cancelled["status"] == "cancelled"


def test_cfo_budget_review_and_zero_rupee_enforcement(company_db):
    request = request_approval(
        company_db,
        action_type="spend",
        action_description="Purchase a software subscription",
        requested_amount=100,
    )
    assert request["budget_review_status"] == "pending"

    reviewed = review_budget(
        request["approval_id"],
        company_db,
        reviewed_by_role_id="cfo",
        approved=True,
        note="Zero-rupee budget prohibits this.",
    )
    assert reviewed["budget_review_status"] == "rejected"
    assert reviewed["budget_reviewed_by_role_id"] == "cfo"

    with pytest.raises(ValueError):
        decide_approval(
            request["approval_id"],
            "approved",
            company_db,
            decided_by_role_id="ceo",
        )


def test_cfo_review_is_required_for_zero_amount_spend(company_db):
    request = request_approval(
        company_db,
        action_type="purchase",
        action_description="Use a free no-cost option",
        requested_amount=0,
    )
    with pytest.raises(ValueError):
        decide_approval(
            request["approval_id"],
            "approved",
            company_db,
            decided_by_role_id="ceo",
        )

    review_budget(
        request["approval_id"],
        company_db,
        reviewed_by_role_id="cfo",
        approved=True,
        note="Confirmed zero cost.",
    )
    approved = decide_approval(
        request["approval_id"],
        "approved",
        company_db,
        decided_by_role_id="ceo",
    )
    assert approved["status"] == "approved"


def test_non_cfo_cannot_review_budget(company_db):
    request = request_approval(
        company_db,
        action_type="payment",
        action_description="Payment request",
        requested_amount=0,
    )
    with pytest.raises(ValueError):
        review_budget(
            request["approval_id"],
            company_db,
            reviewed_by_role_id="ceo",
            approved=True,
        )


def test_governance_requires_founder_for_external_actions(company_db):
    assert requires_founder_approval("external_send")
    assert requires_founder_approval("publishing")
    assert requires_founder_approval("unknown_future_action")
    assert not requires_founder_approval("internal_analysis")

    result = evaluate_action("external_send", company_db)
    assert result["allowed"] is False

    request = request_approval(
        company_db,
        action_type="external_send",
        action_description="Send a message",
    )
    assert evaluate_action("external_send", company_db, approval_id=request["approval_id"])["allowed"] is False

    decide_approval(
        request["approval_id"],
        "approved",
        company_db,
        decided_by_role_id="ceo",
    )
    assert evaluate_action("external_send", company_db, approval_id=request["approval_id"])["allowed"] is True


def test_governance_blocks_nonzero_spending_even_with_approval_record(company_db):
    request = request_approval(
        company_db,
        action_type="spend",
        action_description="Paid purchase",
        requested_amount=50,
    )
    result = evaluate_action(
        "spend",
        company_db,
        approval_id=request["approval_id"],
        amount=50,
    )
    assert result["allowed"] is False
    assert "zero-rupee" in result["reason"]


def test_governance_rejects_mismatched_approval_type(company_db):
    request = request_approval(
        company_db,
        action_type="publishing",
        action_description="Publish a post",
    )
    decide_approval(
        request["approval_id"],
        "approved",
        company_db,
        decided_by_role_id="ceo",
    )
    assert evaluate_action(
        "external_send",
        company_db,
        approval_id=request["approval_id"],
    )["allowed"] is False


def test_internal_analysis_does_not_need_approval(company_db):
    result = evaluate_action("internal_analysis", company_db)
    assert result["allowed"] is True
    assert result["requires_approval"] is False


def test_agent_run_lifecycle_and_audit_filters(company_db):
    run = start_agent_run(
        company_db,
        role_id="hod_jarvis",
        project_id="jarvis_py",
        summary="Started implementation.",
    )
    assert run["status"] == "started"
    assert run["finished_at"] is None

    finished = finish_agent_run(
        run["run_id"],
        "completed",
        company_db,
        summary="Implementation completed.",
    )
    assert finished["status"] == "completed"
    assert finished["summary"] == "Implementation completed."
    assert finished["finished_at"] is not None

    assert get_agent_run(run["run_id"], company_db)["status"] == "completed"
    assert len(list_agent_runs(company_db, project_id="jarvis_py")) == 1
    assert len(list_agent_runs(company_db, status="completed")) == 1


def test_agent_run_cannot_be_finished_twice(company_db):
    run = start_agent_run(company_db, role_id="specialist")
    finish_agent_run(run["run_id"], "failed", company_db)
    with pytest.raises(ValueError):
        finish_agent_run(run["run_id"], "completed", company_db)


def test_agent_run_rejects_invalid_final_status(company_db):
    run = start_agent_run(company_db)
    with pytest.raises(ValueError):
        finish_agent_run(run["run_id"], "started", company_db)
