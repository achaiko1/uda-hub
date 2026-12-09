from uuid import uuid4

from agentic.workflow import orchestrator
from agentic.tools.support_tools import (
    lookup_account,
    check_subscription
)
from langchain_core.messages import HumanMessage
from tests.test_environment import isolated_test_environment


EMAIL = "bob.stone@granite.com"


def run_ticket(question, email=EMAIL, metadata=None, config=None):
    if config is None:
        config = {
            "configurable": {
                "thread_id": str(uuid4())
            }
        }

    data = {
        "messages": [HumanMessage(content=question)],
        "metadata": metadata or {}
    }

    if email:
        data["email"] = email

    return orchestrator.invoke(data, config=config)


def test_knowledge():
    result = run_ticket("How do I reset my password?")

    assert result["classification"] == "knowledge"
    assert result["status"] == "resolved"
    assert result["article_id"]

    print("PASS: Knowledge retrieval")


def test_operations():
    result = run_ticket(
        "What is my subscription status and monthly quota?"
    )

    assert result["classification"] == "operations"
    assert result["status"] == "resolved"
    assert "subscription_lookup" in result["tool_usage"]
    assert result["tool_results"]
    assert result["execution_trace"]

    assert any(
        item["tool"] == "subscription_lookup"
        and item["success"]
        for item in result["execution_trace"]
    )

    print("PASS: Dynamic support operations")



def test_escalation():
    result = run_ticket(
        "I was charged twice and want a refund"
    )

    assert result["status"] == "escalated"
    assert result["escalation_summary"]

    print("PASS: Escalation")


def test_urgent_ticket():
    result = run_ticket(
        "I need help with my account",
        metadata={"urgency": "high"}
    )

    assert result["classification"] == "urgent"
    assert result["status"] == "escalated"

    print("PASS: Metadata-based routing")


def test_invalid_customer():
    assert not lookup_account("invalid-email")["success"]
    assert not check_subscription("fake@example.com")["success"]

    print("PASS: Tool validation and error handling")


def test_persistent_memory():
    first = run_ticket(
        "How do I reset my password?",
        metadata={"preferences": "Keep responses to one sentence"}
    )

    assert first["saved_ticket_id"]

    second = run_ticket("How do I reserve an event?")

    assert second["history"]
    assert any(
        item["ticket_id"] == first["saved_ticket_id"]
        for item in second["history"]
    )
    assert second["preferences"] == "Keep responses to one sentence"

    print("PASS: Persistent history and preferences")


def test_session_memory():
    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    first = run_ticket(
        "What is my subscription status?",
        config=config
    )

    second = run_ticket(
        "And what is my monthly quota?",
        email=None,
        config=config
    )

    assert first["status"] == "resolved"
    assert second["status"] == "resolved"
    assert second["email"] == EMAIL
    assert len(second["messages"]) == 4

    snapshot = orchestrator.get_state(config)
    assert snapshot.values["tool_usage"]

    print("PASS: Session memory and checkpoint inspection")


if __name__ == "__main__":
    with isolated_test_environment() as orchestrator:
        test_knowledge()
        test_operations()
        test_escalation()
        test_urgent_ticket()
        test_invalid_customer()
        test_persistent_memory()
        test_session_memory()

        print("\nALL 7 TESTS PASSED")
