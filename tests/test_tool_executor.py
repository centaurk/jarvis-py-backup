import pytest

from core.agent import registry, tool_executor
from core.company import audit
from core.company.audit import list_agent_runs
from core.company.organization import seed_organization


@pytest.fixture
def tool_audit_db(tmp_path, monkeypatch):
    """Keep executor audit tests isolated from the user's real database."""
    db_path = tmp_path / "company.db"

    def _seed():
        return seed_organization(db_path)

    def _start(**kwargs):
        return audit.start_agent_run(db_path, **kwargs)

    def _finish(run_id, status, *, summary=None):
        return audit.finish_agent_run(
            run_id,
            status,
            db_path,
            summary=summary,
        )

    monkeypatch.setattr(tool_executor, "seed_organization", _seed)
    monkeypatch.setattr(tool_executor, "start_agent_run", _start)
    monkeypatch.setattr(tool_executor, "finish_agent_run", _finish)

    return db_path


def test_dispatches_with_args(monkeypatch, tool_audit_db):
    captured = {}

    @registry.tool(
        "echo",
        "echo",
        params={"msg": {"type": "str", "required": True}},
    )
    def _echo(msg):
        captured["msg"] = msg
        return f"said {msg}"

    # Test-only classification; never add test tools to production policy.
    monkeypatch.setattr(
        tool_executor,
        "get_tool_policy",
        lambda name: "internal_draft" if name == "echo" else None,
    )

    out = tool_executor.execute_tool(
        registry.ToolCall("echo", {"msg": "hi"})
    )

    assert out == "said hi"
    assert captured["msg"] == "hi"

    runs = list_agent_runs(tool_audit_db)
    assert len(runs) == 1
    assert runs[0]["role_id"] == "hod_jarvis"
    assert runs[0]["project_id"] == "jarvis_py"
    assert runs[0]["status"] == "completed"


def test_unknown_tool_returns_none():
    assert tool_executor.execute_tool(
        registry.ToolCall("nope", {})
    ) is None


def test_handler_error_returns_message(monkeypatch, tool_audit_db):
    @registry.tool("boom", "boom")
    def _boom():
        raise RuntimeError("kaboom")

    monkeypatch.setattr(
        tool_executor,
        "get_tool_policy",
        lambda name: "internal_draft" if name == "boom" else None,
    )

    out = tool_executor.execute_tool(
        registry.ToolCall("boom", {})
    )

    assert out == "Tool execution failed."

    runs = list_agent_runs(tool_audit_db)
    assert len(runs) == 1
    assert runs[0]["status"] == "failed"


def test_unclassified_tool_is_blocked():
    @registry.tool("unclassified_test_tool", "unclassified")
    def _unclassified():
        return "should not run"

    out = tool_executor.execute_tool(
        registry.ToolCall("unclassified_test_tool", {})
    )

    assert "not classified" in out.lower()


def test_sensitive_tool_is_blocked_without_approval():
    @registry.tool("read_clipboard", "read clipboard")
    def _clipboard():
        return "private data"

    out = tool_executor.execute_tool(
        registry.ToolCall("read_clipboard", {})
    )

    assert "approval" in out.lower()


def test_existing_confirmation_managed_tool_can_dispatch(tool_audit_db):
    @registry.tool("delete_file", "delete a file")
    def _delete_file():
        return "confirmation requested"

    out = tool_executor.execute_tool(
        registry.ToolCall("delete_file", {})
    )

    assert out == "confirmation requested"

    runs = list_agent_runs(tool_audit_db)
    assert len(runs) == 1
    assert runs[0]["status"] == "completed"
