import unittest
from unittest.mock import patch

from pydantic import ValidationError
from langchain_core.messages import HumanMessage

from agentic.schemas import (
    SupervisorDecision,
    KnowledgeDecision,
    OperationsDecision
)

from agentic.agents.knowledge import knowledge_agent


class TestStructuredOutputs(unittest.TestCase):

    def test_valid_supervisor_decision(self):
        decision = SupervisorDecision(
            route="knowledge",
            intent="informational",
            reason="Customer requests instructions"
        )

        self.assertEqual(decision.route, "knowledge")

    def test_invalid_supervisor_route(self):
        with self.assertRaises(ValidationError):
            SupervisorDecision(
                route="unknown",
                intent="informational",
                reason="Invalid route"
            )

    def test_invalid_operations_decision(self):
        with self.assertRaises(ValidationError):
            OperationsDecision(
                decision="delete_account",
                answer="Account deleted",
                reason="Invalid operation"
            )

    def test_missing_required_field(self):
        with self.assertRaises(ValidationError):
            KnowledgeDecision(
                decision="resolve",
                answer="Reset your password",
                citations=[1]
            )

    def run_knowledge_test(self, decision):
        source = {
            "article_id": "test-article-1",
            "title": "Password Reset",
            "content": "Use Forgot Password on the login screen."
        }

        retrieval_result = {
            "success": True,
            "confidence": 0.85,
            "article_id": source["article_id"],
            "sources": [source]
        }

        with patch(
            "agentic.agents.knowledge.retrieve_knowledge",
            return_value=retrieval_result
        ):
            with patch(
                "agentic.agents.knowledge.ChatOpenAI"
            ) as mock_llm:

                mock_llm.return_value.with_structured_output.return_value.invoke.return_value = decision

                return knowledge_agent({
                    "messages": [
                        HumanMessage(
                            content="How do I reset my password?"
                        )
                    ]
                })

    def test_valid_citation(self):
        result = self.run_knowledge_test(
            KnowledgeDecision(
                decision="resolve",
                answer="Use Forgot Password.",
                citations=[1],
                reason="Article answers the question"
            )
        )

        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["citation_ids"], [1])
        self.assertIn(
            "[Source 1]",
            result["messages"][-1].content
        )

    def test_out_of_range_citation(self):
        result = self.run_knowledge_test(
            KnowledgeDecision(
                decision="resolve",
                answer="Use Forgot Password.",
                citations=[7],
                reason="Article answers the question"
            )
        )

        self.assertEqual(result["route"], "escalation")

    def test_missing_citations(self):
        result = self.run_knowledge_test(
            KnowledgeDecision(
                decision="resolve",
                answer="Use Forgot Password.",
                citations=[],
                reason="Article answers the question"
            )
        )

        self.assertEqual(result["route"], "escalation")

    def test_duplicate_citations(self):
        result = self.run_knowledge_test(
            KnowledgeDecision(
                decision="resolve",
                answer="Use Forgot Password.",
                citations=[1, 1, 1],
                reason="Article answers the question"
            )
        )

        self.assertEqual(result["citation_ids"], [1])

    def test_empty_answer(self):
        result = self.run_knowledge_test(
            KnowledgeDecision(
                decision="resolve",
                answer="",
                citations=[1],
                reason="Invalid empty answer"
            )
        )

        self.assertEqual(result["route"], "escalation")

    def test_transactional_operations_override(self):
        from unittest.mock import patch
        from langchain_core.messages import HumanMessage
        from agentic.agents.supervisor import supervisor_agent
        from agentic.schemas import SupervisorDecision

        with patch("agentic.agents.supervisor.ChatOpenAI") as mock:
            mock.return_value.with_structured_output.return_value.invoke.return_value = (
                SupervisorDecision(
                    route="operations",
                    intent="transactional",
                    reason="Account modification requested"
                )
            )

            result = supervisor_agent({
                "messages": [
                    HumanMessage(content="Restore my account access")
                ]
            })

            self.assertEqual(result["route"], "escalation")
            self.assertEqual(result["classification"], "escalation")

    def test_unsupported_knowledge_override(self):
        from unittest.mock import patch
        from langchain_core.messages import HumanMessage
        from agentic.agents.supervisor import supervisor_agent
        from agentic.schemas import SupervisorDecision

        with patch("agentic.agents.supervisor.ChatOpenAI") as mock:
            mock.return_value.with_structured_output.return_value.invoke.return_value = (
                SupervisorDecision(
                    route="knowledge",
                    intent="unsupported",
                    reason="Unrelated informational request"
                )
            )

            result = supervisor_agent({
                "messages": [
                    HumanMessage(content="Explain astrophysics")
                ]
            })

            self.assertEqual(result["route"], "escalation")
            self.assertEqual(result["classification"], "escalation")

    def test_valid_operations_preserved(self):
        from unittest.mock import patch
        from langchain_core.messages import HumanMessage
        from agentic.agents.supervisor import supervisor_agent
        from agentic.schemas import SupervisorDecision

        with patch("agentic.agents.supervisor.ChatOpenAI") as mock:
            mock.return_value.with_structured_output.return_value.invoke.return_value = (
                SupervisorDecision(
                    route="operations",
                    intent="account_lookup",
                    reason="Subscription lookup requested"
                )
            )

            result = supervisor_agent({
                "messages": [
                    HumanMessage(content="What is my subscription tier?")
                ]
            })

            self.assertEqual(result["route"], "operations")
            self.assertEqual(result["classification"], "operations")


if __name__ == "__main__":
    unittest.main(verbosity=2)
