"""Central execution policy for built-in JARVIS tools.

Unknown tools fail closed. This policy is intentionally explicit so newly
added plugins cannot silently inherit permission to execute.
"""

TOOL_POLICIES = {
    # Read-only information and analysis.
    "system_status": "internal_read",
    "get_time": "internal_read",
    "get_date": "internal_read",
    "get_day": "internal_read",
    "battery_status": "internal_read",
    "memory_usage": "internal_read",
    "disk_space": "internal_read",
    "uptime": "internal_read",
    "network_status": "internal_read",
    "recent_files": "internal_read",
    "list_files": "internal_read",
    "find_file": "internal_read",
    "read_file": "internal_read",
    "search_files": "internal_analysis",
    "search_local": "internal_analysis",
    "search_my_documents": "internal_analysis",
    "recall_memory": "internal_read",
    "get_profile_value": "internal_read",
    "calculate": "local_calculation",
    "lookup": "internal_analysis",
    "weather": "internal_analysis",

    # Local navigation and reversible operations.
    "open_calculator": "internal_draft",
    "open_youtube": "internal_draft",
    "open_google": "internal_draft",
    "search_web": "internal_draft",
    "open_file": "internal_draft",
    "open_folder": "internal_draft",
    "increase_volume": "internal_draft",
    "decrease_volume": "internal_draft",
    "mute_volume": "internal_draft",
    "remember_fact": "internal_draft",
    "write_file": "internal_draft",
    "index_documents": "internal_analysis",

    # Existing handlers already implement their own user confirmation.
    # Preserve that flow; the executor still records the dispatch attempt.
    "delete_file": "confirmation_managed",
    "forget_memory": "confirmation_managed",
    "move_file": "confirmation_managed",
    "rename_file": "confirmation_managed",

    # Consequential or privacy-sensitive operations require founder approval.
    "open_app": "account_change",
    "close_app": "destructive_action",
    "read_clipboard": "sensitive_read",
    "write_clipboard": "account_change",
}


def get_tool_policy(tool_name):
    """Return the explicit policy category, or None for unknown tools."""
    return TOOL_POLICIES.get(tool_name)


def policy_is_allowed(category):
    """Only known internal categories and existing confirmation handlers run."""
    return category in {
        "internal_read",
        "internal_analysis",
        "internal_draft",
        "local_calculation",
        "confirmation_managed",
    }
