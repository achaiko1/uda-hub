from fastapi import FastAPI, HTTPException
from api.serializers import serialize_chat_response
from api.schemas import (
    HealthResponse,
    SessionRequest,
    SessionResponse
)
from api.schemas import (
    SessionMessage,
    SessionHistoryResponse
)
from api.session_store import create_session

from time import perf_counter

import logging

from fastapi import Request
from fastapi.responses import JSONResponse
from agentic.exceptions import InfrastructureError

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from langchain_core.messages import HumanMessage

from api.schemas import ChatRequest, ChatResponse
from api.session_store import authorize_session

from agentic.workflow import orchestrator
from agentic.session_manager import (
    invoke_session,
    SessionIdentityError
)

app = FastAPI(
    title="UDA-Hub API",
    description=(
        "Multi-agent customer support platform with "
        "hybrid RAG, dynamic tool execution and "
        "persistent session memory."
    ),
    version="1.0.0"
)
security = HTTPBearer(auto_error=False)
logger = logging.getLogger("uvicorn.error")


@app.exception_handler(InfrastructureError)
async def infrastructure_error_handler(
    request: Request,
    exc: InfrastructureError
):
    logger.error(
        "Infrastructure failure: %s",
        type(exc).__name__
    )

    return JSONResponse(
        status_code=503,
        content={
            "detail": "Temporary service unavailable"
        }
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(
    request: Request,
    exc: Exception
):
    logger.error(
        "Unexpected application failure: %s",
        type(exc).__name__
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error"
        }
    )



@app.get(
    "/health",
    response_model=HealthResponse,
    tags=["System"]
)
def health_check():
    return {
        "status": "healthy",
        "service": "uda-hub",
        "version": "1.0.0"
    }


@app.post(
    "/sessions",
    response_model=SessionResponse,
    status_code=201,
    tags=["Sessions"]
)
def new_session(request: SessionRequest):
    email = request.email.strip().lower()

    if "@" not in email:
        raise HTTPException(
            status_code=400,
            detail="Invalid email address"
        )

    return create_session(email)

@app.post(
    "/chat",
    response_model=ChatResponse,
    tags=["Chat"]
)
def chat(
    request: ChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Access token required"
        )

    email = authorize_session(
        request.session_id,
        credentials.credentials
    )

    if email is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid session or access token"
        )

    config = {
        "configurable": {
            "thread_id": request.session_id
        }
    }

    start = perf_counter()

    try:
        result = invoke_session(
            orchestrator=orchestrator,
            data={
                "messages": [
                    HumanMessage(content=request.message)
                ],
                "metadata": {"channel": "api"}
            },
            config=config,
            email=email
        )

    except SessionIdentityError:
        raise HTTPException(
            status_code=403,
            detail="Session identity mismatch"
        )

    latency_ms = (perf_counter() - start) * 1000

    if result.get("status") == "error":
        raise HTTPException(
            status_code=503,
            detail="Temporary service unavailable"
        )

    return serialize_chat_response(
        session_id=request.session_id,
        state=result,
        latency_ms=latency_ms
    )


@app.get(
    "/sessions/{session_id}",
    response_model=SessionHistoryResponse,
    tags=["Sessions"]
)
def get_session_history(
    session_id: str,
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Access token required"
        )

    email = authorize_session(
        session_id,
        credentials.credentials
    )

    if email is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid session or access token"
        )

    config = {
        "configurable": {
            "thread_id": session_id
        }
    }

    snapshot = orchestrator.get_state(config)
    state = snapshot.values

    stored_email = state.get("email")

    if stored_email and stored_email.lower() != email.lower():
        raise HTTPException(
            status_code=403,
            detail="Session identity mismatch"
        )

    messages = [
        SessionMessage(
            role="user" if message.type == "human" else "assistant",
            content=str(message.content)
        )
        for message in state.get("messages", [])
        if message.type in ("human", "ai")
    ]

    last_response = None

    state_messages = state.get("messages", [])

    if (
        not snapshot.next
        and state_messages
        and state_messages[-1].type == "ai"
        and state.get("status") in (
            "resolved",
            "escalated",
            "pending"
        )
    ):
        last_response = serialize_chat_response(
            session_id=session_id,
            state=state
        )

    return SessionHistoryResponse(
        session_id=session_id,
        messages=messages,
        message_count=len(messages),
        status=state.get("status", ""),
        classification=state.get("classification", ""),
        saved_ticket_id=state.get("saved_ticket_id", ""),
        last_response=last_response
    )
