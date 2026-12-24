from core.agent import registry
from core.company.audit import start_agent_run, finish_agent_run
from core.company.governance import evaluate_action
from core.company.organization import seed_organization
from core.company.tool_policy import get_tool_policy, policy_is_allowed
from core.utils.logger import logger


def _check_tool_policy(call, approval_id):
    """Return a denial message when policy or governance blocks a tool."""
    category = get_tool_policy(call.name)

    if category is None:
        logger.warning("Blocked unclassified tool: %r", call.name)
        return "This tool is not classified by the JARVIS execution policy."

    if policy_is_allowed(category):
        return None

    decision = evaluate_action(category, approval_id=approval_id)
    if decision.get("allowed", False):
        return None

    logger.warning(
        "Governance blocked tool %r: %s",
        call.name,
        decision.get("reason", "approval required"),
    )
    return (
        "This action requires explicit founder approval before "
        "JARVIS can execute it."
    )


def _start_tool_audit(tool_name):
    """Create an audit run after ensuring its organization records exist."""
    try:
        seed_organization()
        run = start_agent_run(
            role_id="hod_jarvis",
            project_id="jarvis_py",
            summary="Tool dispatch: " + tool_name,
        )
        return run["run_id"]
    except Exception:
        logger.exception("Could not create tool audit record")
        return None


def _finish_tool_audit(run_id, status, tool_name):
    """Finish an audit run and report whether the update succeeded."""
    outcome = "failed" if status == "failed" else "returned"

    try:
        finish_agent_run(
            run_id,
            status,
            summary="Tool " + outcome + ": " + tool_name,
        )
        return True
    except Exception:
        if status == "failed":
            logger.exception("Could not finish failed tool audit record")
        else:
            logger.exception("Could not finish tool audit record")
        return False


def execute_tool(call, *, approval_id=None):
    """Execute a registered tool after policy and governance checks.

    The approval ID is a trusted executor argument, never read from
    untrusted tool-call arguments.
    """
    spec = registry.get(call.name)

    if spec is None:
        logger.warning("No such tool: %r", call.name)
        return None

    denial = _check_tool_policy(call, approval_id)
    if denial is not None:
        return denial

    run_id = _start_tool_audit(call.name)
    if run_id is None:
        return (
            "Tool execution blocked because the audit record "
            "could not be created."
        )

    try:
        result = spec.handler(**call.args)
    except Exception as exc:
        logger.exception("Tool Execution Error: %s", exc)
        _finish_tool_audit(run_id, "failed", call.name)
        return "Tool execution failed."

    if not _finish_tool_audit(run_id, "completed", call.name):
        return (
            "The tool returned, but its audit record could not be "
            "completed. Check the company audit database."
        )

    return result
