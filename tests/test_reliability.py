import unittest

from unittest.mock import patch, MagicMock
from sqlalchemy.exc import SQLAlchemyError
from langchain_core.messages import HumanMessage, AIMessage

from agentic.exceptions import (
    LLMExecutionError,
    RetrievalError,
    DatabaseError,
    PersistenceError
)

from agentic.agents.supervisor import supervisor_agent
from agentic.agents.operations import operations_agent
from agentic.agents.escalation import escalation_agent

from agentic.tools.knowledge_tools import retrieve_knowledge
from agentic.tools.tool_executor import execute_tool_call
from agentic.workflow import persist_ticket

from agentic.session_manager import (
    invoke_session,
    create_session_config,
    SessionIdentityError
)


EMAIL = "bob.stone@granite.com"


class TestReliability(unittest.TestCase):

    @patch(
        "agentic.agents.supervisor.ChatOpenAI",
        side_effect=RuntimeError("API failure")
    )
    def test_supervisor_failure(self, mock_llm):
        with self.assertRaises(LLMExecutionError):
            supervisor_agent({
                "messages": [
                    HumanMessage(content="Reset my password")
                ]
            })

    @patch(
        "agentic.tools.knowledge_tools.get_retriever",
        side_effect=RuntimeError("Retrieval failure")
    )
    def test_retrieval_failure(self, mock_retriever):
        with self.assertRaises(RetrievalError):
            retrieve_knowledge("Reset my password")

    @patch(
        "agentic.agents.operations.run_tool_loop",
        side_effect=RuntimeError("API failure")
    )
    def test_operations_failure(self, mock_executor):
        with self.assertRaises(LLMExecutionError):
            operations_agent({
                "messages": [
                    HumanMessage(content="My quota?")
                ],
                "email": EMAIL
            })

    @patch(
        "agentic.tools.support_tools.get_session",
        side_effect=SQLAlchemyError("Database failure")
    )
    def test_database_failure(self, mock_session):
        with self.assertRaises(DatabaseError):
            execute_tool_call(
                {
                    "name": "subscription_lookup",
                    "args": {"email": EMAIL}
                },
                EMAIL
            )

    @patch(
        "agentic.agents.escalation.ChatOpenAI",
        side_effect=RuntimeError("API failure")
    )
    def test_escalation_fallback(self, mock_llm):
        result = escalation_agent({
            "messages": [
                HumanMessage(content="I was charged twice")
            ],
            "resolution_reason": "Billing dispute"
        })

        self.assertEqual(result["status"], "escalated")
        self.assertTrue(result["summary_generation_failed"])
        self.assertIn(
            "I was charged twice",
            result["escalation_summary"]
        )

    @patch(
        "agentic.workflow.save_interaction",
        side_effect=RuntimeError("Write failure")
    )
    def test_persistence_failure(self, mock_save):
        with self.assertRaises(PersistenceError):
            persist_ticket({
                "email": EMAIL,
                "messages": [
                    HumanMessage(content="My quota?"),
                    AIMessage(content="Your quota is 4")
                ],
                "status": "resolved",
                "classification": "operations"
            })

    def test_session_error_response(self):
        graph = MagicMock()
        graph.get_state.return_value.values = {}
        graph.invoke.side_effect = LLMExecutionError(
            "API failure"
        )

        result = invoke_session(
            graph,
            {},
            create_session_config(),
            EMAIL
        )

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["saved_ticket_id"], "")
        self.assertEqual(
            result["error_type"],
            "LLMExecutionError"
        )

    def test_cross_customer_session(self):
        graph = MagicMock()
        graph.get_state.return_value.values = {
            "email": EMAIL
        }

        with self.assertRaises(SessionIdentityError):
            invoke_session(
                graph,
                {},
                create_session_config(),
                "alice.kingsley@wonderland.com"
            )

        graph.invoke.assert_not_called()

    @patch(
        "agentic.workflow.save_interaction",
        return_value=None
    )
    def test_unsaved_escalation(self, mock_save):
        with self.assertRaises(PersistenceError):
            persist_ticket({
                "email": EMAIL,
                "messages": [
                    HumanMessage(content="Refund request"),
                    AIMessage(content="Escalating your issue")
                ],
                "status": "escalated",
                "classification": "transactional"
            })


if __name__ == "__main__":
    unittest.main()
