from langchain_core.tools import tool

from agentic.tools.support_tools import (
    lookup_account,
    check_subscription
)


@tool
def account_lookup(email: str) -> dict:
    """Retrieve registered name, email, account existence
    and blocked status.

    Use only when account-level information is requested.
    Not required for subscription status, tier or quota.
    """
    return lookup_account(email)


@tool
def subscription_lookup(email: str) -> dict:
    """Retrieve subscription status, membership tier
    and monthly experience quota in a single call.

    Supports any combination of these subscription fields.
    Does not require a separate account lookup.
    """
    return check_subscription(email)


SUPPORT_TOOLS = [
    account_lookup,
    subscription_lookup
]


TOOL_REGISTRY = {
    support_tool.name: support_tool
    for support_tool in SUPPORT_TOOLS
}