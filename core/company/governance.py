"""Fail-closed governance checks for company actions."""

from core.company.approvals import get_approval


FOUNDER_APPROVAL_ACTIONS = {
    "external_send",
    "email_send",
    "message_send",
    "publishing",
    "publish",
    "agreement",
    "contract",
    "account_change",
    "account_changes",
    "destructive_action",
    "delete",
    "spend",
    "purchase",
    "payment",
    "paid_service",
}

ZERO_BUDGET_ACTIONS = {"spend", "purchase", "payment", "paid_service"}


def requires_founder_approval(action_type):
    """Unknown action types fail closed and require founder approval."""
    if not isinstance(action_type, str) or not action_type.strip():
        return True
    return action_type.strip().lower() not in {
        "internal_read",
        "internal_analysis",
        "internal_draft",
        "local_calculation",
    }


def _validate_approval_record(approval, normalized):
    """Return a denial reason when an approval record is not sufficient."""
    if approval["action_type"] != normalized:
        return "Approval action type does not match."
    if approval["status"] != "approved":
        return "Approval has not been granted."
    if approval["decided_by_role_id"] != "ceo":
        return "Founder decision provenance is missing."
    if normalized in ZERO_BUDGET_ACTIONS:
        if approval["requested_amount"] > 0:
            return "CFO zero-budget review is not satisfied."
        if approval["budget_review_status"] != "approved":
            return "CFO zero-budget review is not satisfied."
    return None


def evaluate_action(
    action_type,
    db_path=None,
    *,
    approval_id=None,
    amount=0,
):
    """Evaluate permission only; this function never performs the action."""
    if not isinstance(action_type, str) or not action_type.strip():
        return {"allowed": False, "reason": "Invalid action type."}

    normalized = action_type.strip().lower()

    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        return {"allowed": False, "reason": "Invalid amount."}
    if amount < 0:
        return {"allowed": False, "reason": "Negative amounts are invalid."}

    if normalized in ZERO_BUDGET_ACTIONS and amount > 0:
        return {
            "allowed": False,
            "requires_approval": True,
            "reason": "Blocked by the zero-rupee budget.",
        }

    if not requires_founder_approval(normalized):
        return {
            "allowed": True,
            "requires_approval": False,
            "reason": "Internal action does not require founder approval.",
        }

    if approval_id is None:
        return {
            "allowed": False,
            "requires_approval": True,
            "reason": "Explicit founder approval is required.",
        }

    try:
        approval = get_approval(approval_id, db_path)
    except ValueError:
        return {
            "allowed": False,
            "requires_approval": True,
            "reason": "Approval record was not found.",
        }

    denial_reason = _validate_approval_record(approval, normalized)
    if denial_reason:
        return {
            "allowed": False,
            "requires_approval": True,
            "reason": denial_reason,
        }

    return {
        "allowed": True,
        "requires_approval": True,
        "reason": "Matching explicit founder approval is recorded.",
    }
