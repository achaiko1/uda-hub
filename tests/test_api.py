import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock

from fastapi.testclient import TestClient
from langchain_core.messages import HumanMessage, AIMessage

from api.main import app
from api import session_store
from agentic.exceptions import InfrastructureError


EMAIL = "bob.stone@granite.com"


class TestAPI(unittest.TestCase):

    def setUp(self):
        self.temp_dir = TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        db_path = Path(self.temp_dir.name) / "sessions.db"

        self.db_patch = patch.object(
            session_store,
            "DB_PATH",
            db_path
        )

        self.db_patch.start()
        self.addCleanup(self.db_patch.stop)

        session_store.initialize_database()

        self.client = TestClient(
            app,
            raise_server_exceptions=False
        )

        self.addCleanup(self.client.close)

    def create_test_session(self):
        response = self.client.post(
            "/sessions",
            json={"email": EMAIL}
        )

        self.assertEqual(response.status_code, 201)

        session = response.json()

        return (
            session["session_id"],
            {
                "Authorization":
                    f"Bearer {session['access_token']}"
            }
        )

    def test_health(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["status"],
            "healthy"
        )

    def test_session_creation(self):
        session_id, headers = self.create_test_session()

        self.assertTrue(session_id)
        self.assertIn("Authorization", headers)

    def test_invalid_email(self):
        response = self.client.post(
            "/sessions",
            json={"email": "invalid-email"}
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_token(self):
        response = self.client.post(
            "/chat",
            json={
                "session_id": "test-session",
                "message": "My quota?"
            }
        )

        self.assertEqual(response.status_code, 401)

    @patch("api.main.invoke_session")
    def test_invalid_token(self, mock_invoke):
        session_id, _ = self.create_test_session()

        response = self.client.post(
            "/chat",
            headers={
                "Authorization": "Bearer invalid-token"
            },
            json={
                "session_id": session_id,
                "message": "My quota?"
            }
        )

        self.assertEqual(response.status_code, 401)
        mock_invoke.assert_not_called()

    @patch("api.main.invoke_session")
    def test_cross_session_access(self, mock_invoke):
        _, headers = self.create_test_session()
        other_id, _ = self.create_test_session()

        response = self.client.post(
            "/chat",
            headers=headers,
            json={
                "session_id": other_id,
                "message": "My quota?"
            }
        )

        self.assertEqual(response.status_code, 401)
        mock_invoke.assert_not_called()

    def test_empty_message(self):
        session_id, headers = self.create_test_session()

        response = self.client.post(
            "/chat",
            headers=headers,
            json={
                "session_id": session_id,
                "message": ""
            }
        )

        self.assertEqual(response.status_code, 422)

    @patch("api.main.invoke_session")
    def test_successful_chat(self, mock_invoke):
        session_id, headers = self.create_test_session()

        mock_invoke.return_value = {
            "messages": [
                AIMessage(content="Your monthly quota is 4.")
            ],
            "status": "resolved",
            "classification": "operations",
            "intent": "account_lookup",
            "confidence": 1.0,
            "tool_usage": ["subscription_lookup"],
            "saved_ticket_id": "test-ticket"
        }

        response = self.client.post(
            "/chat",
            headers=headers,
            json={
                "session_id": session_id,
                "message": "My quota?"
            }
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["status"], "resolved")
        self.assertEqual(
            result["response"],
            "Your monthly quota is 4."
        )
        self.assertIn(
            "subscription_lookup",
            result["tool_usage"]
        )
        self.assertGreaterEqual(result["latency_ms"], 0)

        mock_invoke.assert_called_once()

        self.assertEqual(
            mock_invoke.call_args.kwargs["email"],
            EMAIL
        )

    @patch("api.main.invoke_session")
    def test_service_unavailable(self, mock_invoke):
        session_id, headers = self.create_test_session()

        mock_invoke.return_value = {
            "status": "error"
        }

        response = self.client.post(
            "/chat",
            headers=headers,
            json={
                "session_id": session_id,
                "message": "My quota?"
            }
        )

        self.assertEqual(response.status_code, 503)

    @patch("api.main.orchestrator")
    def test_session_history(self, mock_graph):
        session_id, headers = self.create_test_session()

        snapshot = MagicMock()

        snapshot.values = {
            "email": EMAIL,
            "messages": [
                HumanMessage(content="My quota?"),
                AIMessage(content="Your quota is 4.")
            ],
            "status": "resolved",
            "classification": "operations"
        }

        mock_graph.get_state.return_value = snapshot

        response = self.client.get(
            f"/sessions/{session_id}",
            headers=headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()

        self.assertEqual(result["message_count"], 2)
        self.assertEqual(
            result["messages"][0]["role"],
            "user"
        )
        self.assertEqual(
            result["messages"][1]["role"],
            "assistant"
        )

    @patch("api.main.orchestrator")
    def test_unauthorized_history(self, mock_graph):
        session_id, _ = self.create_test_session()

        response = self.client.get(
            f"/sessions/{session_id}",
            headers={
                "Authorization": "Bearer invalid-token"
            }
        )

        self.assertEqual(response.status_code, 401)
        mock_graph.get_state.assert_not_called()

    @patch("api.main.orchestrator")
    def test_infrastructure_exception(self, mock_graph):
        session_id, headers = self.create_test_session()

        mock_graph.get_state.side_effect = InfrastructureError(
            "Simulated infrastructure failure"
        )

        response = self.client.get(
            f"/sessions/{session_id}",
            headers=headers
        )

        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json()["detail"],
            "Temporary service unavailable"
        )

    @patch("api.main.orchestrator")
    def test_unexpected_exception(self, mock_graph):
        session_id, headers = self.create_test_session()

        mock_graph.get_state.side_effect = RuntimeError(
            "Simulated internal failure"
        )

        response = self.client.get(
            f"/sessions/{session_id}",
            headers=headers
        )

        self.assertEqual(response.status_code, 500)
        self.assertEqual(
            response.json()["detail"],
            "Internal server error"
        )

    def test_persistent_session_credentials(self):
        session = session_store.create_session(EMAIL)

        session_store.initialize_database()

        email = session_store.authorize_session(
            session["session_id"],
            session["access_token"]
        )

        self.assertEqual(email, EMAIL)

    @patch("api.main.invoke_session")
    def test_tool_execution_telemetry(self, mock_invoke):
        session_id, headers = self.create_test_session()

        mock_invoke.return_value = {
            "messages": [
                AIMessage(content="Your monthly quota is 4.")
            ],
            "status": "resolved",
            "classification": "operations",
            "tool_usage": ["subscription_lookup"],
            "execution_trace": [
                {
                    "iteration": 1,
                    "tool": "subscription_lookup",
                    "success": True,
                    "latency_ms": 4.10,
                    "error": None
                }
            ]
        }

        response = self.client.post(
            "/chat",
            headers=headers,
            json={
                "session_id": session_id,
                "message": "What is my monthly quota?"
            }
        )

        self.assertEqual(response.status_code, 200)

        trace = response.json()["execution_trace"][0]

        self.assertEqual(trace["tool"], "subscription_lookup")
        self.assertEqual(trace["iteration"], 1)
        self.assertTrue(trace["success"])
        self.assertAlmostEqual(trace["latency_ms"], 4.10)
        self.assertIsNone(trace["error"])

    @patch("api.main.invoke_session")
    def test_source_citation_mapping(self, mock_invoke):
        session_id, headers = self.create_test_session()

        mock_invoke.return_value = {
            "messages": [
                AIMessage(
                    content="Reset your password. [Source 3]"
                )
            ],
            "status": "resolved",
            "classification": "knowledge",
            "citation_ids": [3],
            "cited_sources": [
                {
                    "article_id": "article-123",
                    "title": "Login Issues",
                    "content": "Use Forgot Password.",
                    "semantic_score": 0.45,
                    "keyword_score": 6.161,
                    "hybrid_score": 0.0492
                }
            ]
        }

        response = self.client.post(
            "/chat",
            headers=headers,
            json={
                "session_id": session_id,
                "message": "How do I reset my password?"
            }
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()
        source = result["sources"][0]

        self.assertEqual(result["citation_ids"], [3])
        self.assertEqual(source["citation_id"], 3)
        self.assertEqual(source["article_id"], "article-123")
        self.assertEqual(source["title"], "Login Issues")
        self.assertEqual(
            source["content"],
            "Use Forgot Password."
        )
        self.assertAlmostEqual(
            source["semantic_score"], 0.45
        )

    @patch("api.main.orchestrator")
    def test_execution_metadata_recovery(self, mock_graph):
        session_id, headers = self.create_test_session()

        snapshot = MagicMock()
        snapshot.next = ()

        snapshot.values = {
            "email": EMAIL,
            "messages": [
                HumanMessage(content="My quota?"),
                AIMessage(content="Your quota is 4.")
            ],
            "status": "resolved",
            "classification": "operations",
            "intent": "account_lookup",
            "saved_ticket_id": "test-ticket",
            "tool_usage": ["subscription_lookup"],
            "resolution_reason": "Subscription verified.",
            "execution_trace": [
                {
                    "iteration": 1,
                    "tool": "subscription_lookup",
                    "success": True,
                    "latency_ms": 4.10,
                    "error": None
                }
            ]
        }

        mock_graph.get_state.return_value = snapshot

        response = self.client.get(
            f"/sessions/{session_id}",
            headers=headers
        )

        self.assertEqual(response.status_code, 200)

        result = response.json()
        recovered = result["last_response"]

        self.assertEqual(result["message_count"], 2)
        self.assertIsNotNone(recovered)
        self.assertEqual(
            recovered["classification"], "operations"
        )
        self.assertEqual(
            recovered["saved_ticket_id"], "test-ticket"
        )
        self.assertEqual(
            recovered["resolution_reason"],
            "Subscription verified."
        )
        self.assertAlmostEqual(
            recovered["execution_trace"][0]["latency_ms"],
            4.10
        )
        self.assertIsNone(recovered["latency_ms"])
        mock_graph.invoke.assert_not_called()



if __name__ == "__main__":
    unittest.main()
