import unittest
from unittest.mock import patch

from langchain_core.messages import AIMessage

from agentic.tools.tool_executor import (
    execute_tool_call,
    run_tool_loop
)


EMAIL = "bob.stone@granite.com"

VALID_CALL = {
    "name": "subscription_lookup",
    "args": {"email": EMAIL},
    "id": "call_1",
    "type": "tool_call"
}


class TestToolExecution(unittest.TestCase):

    def test_authorized_tool(self):
        with patch(
            "agentic.tools.tool_executor.TOOL_REGISTRY"
        ) as registry:

            registry.__contains__.return_value = True

            registry.__getitem__.return_value.invoke.return_value = {
                "success": True,
                "monthly_quota": 4
            }

            result = execute_tool_call(VALID_CALL, EMAIL)

            self.assertTrue(result["success"])
            self.assertEqual(result["monthly_quota"], 4)

    def test_unauthorized_tool(self):
        result = execute_tool_call({
            "name": "delete_account",
            "args": {"email": EMAIL}
        }, EMAIL)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Tool is not authorized"
        )

    def test_cross_customer_lookup(self):
        result = execute_tool_call({
            "name": "account_lookup",
            "args": {"email": "alice.kingsley@wonderland.com"}
        }, EMAIL)

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Cross-customer lookup denied"
        )

    def test_missing_arguments(self):
        result = execute_tool_call({
            "name": "subscription_lookup",
            "args": {}
        }, EMAIL)

        self.assertFalse(result["success"])

    def test_unexpected_arguments(self):
        result = execute_tool_call({
            "name": "subscription_lookup",
            "args": {
                "email": EMAIL,
                "admin": True
            }
        }, EMAIL)

        self.assertFalse(result["success"])

    def test_invalid_email_type(self):
        result = execute_tool_call({
            "name": "subscription_lookup",
            "args": {"email": 123}
        }, EMAIL)

        self.assertFalse(result["success"])

    @patch("agentic.tools.tool_executor.execute_tool_call")
    @patch("agentic.tools.tool_executor.ChatOpenAI")
    def test_successful_loop(self, mock_llm, mock_execute):
        mock_execute.return_value = {
            "success": True,
            "monthly_quota": 4
        }

        model = mock_llm.return_value.bind_tools.return_value

        model.invoke.side_effect = [
            AIMessage(content="", tool_calls=[VALID_CALL]),
            AIMessage(content="Your monthly quota is 4.")
        ]

        result = run_tool_loop("What is my quota?", EMAIL)

        self.assertTrue(result["success"])
        self.assertEqual(result["iterations"], 2)
        self.assertEqual(
            result["tool_usage"],
            ["subscription_lookup"]
        )
        mock_execute.assert_called_once()

    @patch("agentic.tools.tool_executor.execute_tool_call")
    @patch("agentic.tools.tool_executor.ChatOpenAI")
    def test_duplicate_call_prevention(
        self, mock_llm, mock_execute
    ):
        mock_execute.return_value = {"success": True}

        model = mock_llm.return_value.bind_tools.return_value

        second_call = {**VALID_CALL, "id": "call_2"}

        model.invoke.side_effect = [
            AIMessage(content="", tool_calls=[VALID_CALL]),
            AIMessage(content="", tool_calls=[second_call]),
            AIMessage(content="Finished.")
        ]

        result = run_tool_loop("Check subscription", EMAIL)

        self.assertTrue(result["success"])
        mock_execute.assert_called_once()

        self.assertEqual(
            result["execution_trace"][1]["error"],
            "Duplicate tool call denied"
        )

    @patch("agentic.tools.tool_executor.execute_tool_call")
    @patch("agentic.tools.tool_executor.ChatOpenAI")
    def test_iteration_limit(self, mock_llm, mock_execute):
        mock_execute.return_value = {"success": True}

        model = mock_llm.return_value.bind_tools.return_value

        model.invoke.return_value = AIMessage(
            content="",
            tool_calls=[VALID_CALL]
        )

        result = run_tool_loop(
            "Check subscription",
            EMAIL,
            max_iterations=2
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Maximum iterations exceeded"
        )

    @patch("agentic.tools.tool_executor.execute_tool_call")
    @patch("agentic.tools.tool_executor.ChatOpenAI")
    def test_tool_call_limit(self, mock_llm, mock_execute):
        mock_execute.return_value = {"success": True}

        model = mock_llm.return_value.bind_tools.return_value

        model.invoke.return_value = AIMessage(
            content="",
            tool_calls=[
                VALID_CALL,
                {**VALID_CALL, "id": "call_2"}
            ]
        )

        result = run_tool_loop(
            "Check subscription",
            EMAIL,
            max_calls=1
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["error"],
            "Maximum tool calls exceeded"
        )
        mock_execute.assert_called_once()


if __name__ == "__main__":
    unittest.main(verbosity=2)
