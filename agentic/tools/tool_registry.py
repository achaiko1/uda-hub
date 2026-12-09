from langchain_core.tools import tool

from agentic.tools.support_tools import (
    lookup_account,
    check_subscription
)


@tool
def account_lookup(email: str) -> dict:
    """Retrieve a customer's account information, including
    their name and whether their account is blocked."""
    return lookup_account(email)


@tool
def subscription_lookup(email: str) -> dict:
    """Retrieve a customer's subscription status,
    membership tier, and monthly experience quota."""
    return check_subscription(email)


SUPPORT_TOOLS = [
    account_lookup,
    subscription_lookup
]


TOOL_REGISTRY = {
    support_tool.name: support_tool
    for support_tool in SUPPORT_TOOLS
}

