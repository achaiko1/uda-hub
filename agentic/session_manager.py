from uuid import uuid4
import logging

from langchain_core.messages import AIMessage
from agentic.exceptions import InfrastructureError


class SessionIdentityError(Exception):
    pass


def create_session_config(thread_id=None):
    return {
        "configurable": {
            "thread_id": thread_id or str(uuid4())
        }
    }


def validate_session_identity(
    orchestrator,
    config: dict,
    email: str
):
    if not isinstance(email, str) or not email.strip():
        raise SessionIdentityError(
            "Customer identity is required"
        )

    snapshot = orchestrator.get_state(config)
    existing_email = snapshot.values.get("email")

    if existing_email:
        if existing_email.strip().lower() != email.strip().lower():
            raise SessionIdentityError(
                "Session belongs to a different customer"
            )


def invoke_session(
    orchestrator,
    data: dict,
    config: dict,
    email: str
):
    try:
        validate_session_identity(
            orchestrator,
            config,
            email
        )

        payload = {
            **data,
            "email": email.strip().lower()
        }

        return orchestrator.invoke(
            payload,
            config=config
        )

    except SessionIdentityError:
        raise

    except Exception as e:
        logging.getLogger("udahub").error(
            "Session execution failed: %s",
            type(e).__name__
        )

        return {
            "messages": [
                AIMessage(content=(
                    "We're experiencing a temporary service "
                    "issue. Please try again later."
                ))
            ],
            "status": "error",
            "classification": "error",
            "confidence": 0.0,
            "route": "error",
            "error_type": type(e).__name__,
            "tool_usage": [],
            "tool_results": [],
            "execution_trace": [],
            "escalation_summary": "",
            "saved_ticket_id": ""
        }

