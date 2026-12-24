"""Approval requests and explicit founder decisions."""

from pathlib import Path
from uuid import uuid4

from core.company.database import connect, database_path, initialize_database


APPROVAL_STATUSES = {"pending", "approved", "rejected", "cancelled"}
BUDGET_STATUSES = {"not_required", "pending", "approved", "rejected"}


def _path(db_path=None):
    path = Path(db_path) if db_path is not None else database_path()
    initialize_database(path)
    return path


def _get_approval(connection, approval_id):
    row = connection.execute(
        "SELECT * FROM approvals WHERE approval_id = ?",
        (approval_id,),
    ).fetchone()
    if row is None:
        raise ValueError(f"Unknown approval: {approval_id}")
    return dict(row)


def request_approval(
    db_path=None,
    *,
    action_type,
    action_description,
    requested_by_role_id=None,
    rationale="",
    requested_amount=0,
    currency="INR",
):
    """Create a pending approval request. This never executes the action."""
    if not isinstance(action_type, str) or not action_type.strip():
        raise ValueError("Action type must not be empty.")
    if not isinstance(action_description, str) or not action_description.strip():
        raise ValueError("Action description must not be empty.")
    if isinstance(requested_amount, bool) or not isinstance(
        requested_amount, (int, float)
    ):
        raise ValueError("Requested amount must be numeric.")
    if requested_amount < 0:
        raise ValueError("Requested amount cannot be negative.")
    if not isinstance(currency, str) or not currency.strip():
        raise ValueError("Currency must not be empty.")

    action_type = action_type.strip().lower()
    approval_id = uuid4().hex
    is_spend = action_type in {"spend", "purchase", "payment", "paid_service"}

    path = _path(db_path)
    connection = connect(path)
    try:
        with connection:
            connection.execute(
                """
                INSERT INTO approvals (
                    approval_id, requested_by_role_id, action_type,
                    action_description, rationale, requested_amount,
                    currency, budget_review_status
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    approval_id,
                    requested_by_role_id,
                    action_type,
                    action_description.strip(),
                    rationale,
                    float(requested_amount),
                    currency.strip().upper(),
                    "pending" if is_spend else "not_required",
                ),
            )
        return _get_approval(connection, approval_id)
    finally:
        connection.close()


def get_approval(approval_id, db_path=None):
    connection = connect(_path(db_path))
    try:
        return _get_approval(connection, approval_id)
    finally:
        connection.close()


def list_approvals(
    db_path=None,
    *,
    status=None,
    action_type=None,
    requested_by_role_id=None,
):
    if status is not None and status not in APPROVAL_STATUSES:
        raise ValueError(f"Invalid approval status: {status}")

    filters = {
        "status": status,
        "action_type": action_type.strip().lower() if action_type else None,
        "requested_by_role_id": requested_by_role_id,
    }
    conditions = []
    values = []
    for column, value in filters.items():
        if value is not None:
            conditions.append(f"{column} = ?")
            values.append(value)

    query = "SELECT * FROM approvals"
    if conditions:
        query += " WHERE " + " AND ".join(conditions)
    query += " ORDER BY created_at, approval_id"

    connection = connect(_path(db_path))
    try:
        return [
            dict(row)
            for row in connection.execute(query, values).fetchall()
        ]
    finally:
        connection.close()


def review_budget(
    approval_id,
    db_path=None,
    *,
    reviewed_by_role_id,
    approved,
    note="",
):
    """Record the CFO budget review; a review is not founder authorization."""
    if reviewed_by_role_id != "cfo":
        raise ValueError("Only the CFO role may record budget review.")
    if not isinstance(approved, bool):
        raise ValueError("Budget review decision must be boolean.")

    path = _path(db_path)
    connection = connect(path)
    try:
        with connection:
            approval = _get_approval(connection, approval_id)
            if approval["status"] != "pending":
                raise ValueError("Budget review requires a pending request.")
            if approval["action_type"] not in {
                "spend", "purchase", "payment", "paid_service"
            }:
                raise ValueError("This request does not require budget review.")
            if approval["budget_review_status"] != "pending":
                raise ValueError("Budget review has already been recorded.")

            # The company operates under a strict zero-rupee budget.
            if approval["requested_amount"] > 0:
                approved = False

            connection.execute(
                """
                UPDATE approvals
                SET budget_review_status = ?,
                    budget_reviewed_by_role_id = ?,
                    budget_review_note = ?,
                    budget_reviewed_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE approval_id = ?
                """,
                (
                    "approved" if approved else "rejected",
                    reviewed_by_role_id,
                    note,
                    approval_id,
                ),
            )
        return _get_approval(connection, approval_id)
    finally:
        connection.close()


def decide_approval(
    approval_id,
    decision,
    db_path=None,
    *,
    decided_by_role_id,
    note="",
):
    """Record a founder decision. No external action is performed."""
    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be approved or rejected.")
    if decided_by_role_id != "ceo":
        raise ValueError("Only the founder/CEO role may decide approvals.")

    path = _path(db_path)
    connection = connect(path)
    try:
        with connection:
            approval = _get_approval(connection, approval_id)
            if approval["status"] != "pending":
                raise ValueError("Only pending approvals can be decided.")

            if approval["action_type"] in {
                "spend", "purchase", "payment", "paid_service"
            }:
                if approval["requested_amount"] > 0:
                    raise ValueError("Non-zero spending is prohibited by the zero-rupee budget.")
                if approval["budget_review_status"] != "approved":
                    raise ValueError("CFO budget approval is required first.")

            connection.execute(
                """
                UPDATE approvals
                SET status = ?,
                    decided_by_role_id = ?,
                    decision_note = ?,
                    decided_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
                WHERE approval_id = ?
                """,
                (decision, decided_by_role_id, note, approval_id),
            )
        return _get_approval(connection, approval_id)
    finally:
        connection.close()


def cancel_approval(approval_id, db_path=None):
    """Cancel a pending request without executing its action."""
    path = _path(db_path)
    connection = connect(path)
    try:
        with connection:
            approval = _get_approval(connection, approval_id)
            if approval["status"] != "pending":
                raise ValueError("Only pending approvals can be cancelled.")
            connection.execute(
                "UPDATE approvals SET status = 'cancelled' WHERE approval_id = ?",
                (approval_id,),
            )
        return _get_approval(connection, approval_id)
    finally:
        connection.close()
