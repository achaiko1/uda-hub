import re
import json
import logging

from pathlib import Path
from datetime import datetime, timezone

from typing import TypedDict, Annotated
from langchain_core.messages import BaseMessage, HumanMessage
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from agentic.checkpointing import get_checkpointer
from agentic.exceptions import (
    InfrastructureError,
    PersistenceError
)

from agentic.agents.supervisor import supervisor_agent
from agentic.agents.knowledge import knowledge_agent
from agentic.agents.operations import operations_agent
from agentic.agents.escalation import escalation_agent

from agentic.tools.memory_tools import load_history, save_interaction


LOG_DIR = Path(__file__).resolve().parents[1] / "logs"
LOG_DIR.mkdir(exist_ok=True)

logger = logging.getLogger("udahub")
logger.setLevel(logging.INFO)
logger.propagate = False

if not logger.handlers:
    handler = logging.FileHandler(
        LOG_DIR / "workflow.jsonl",
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)


def log_event(event, **details):
    logger.info(json.dumps({
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        **details
    }, default=str))


def logged_agent(name, agent):
    def run(state):
        try:
            result = agent(state)

            log_event(
                    "agent_decision",
                    agent=name,
                    classification=result.get(
                        "classification",
                        state.get("classification")
                    ),
                    route=result.get("route"),
                    intent=result.get("intent", state.get("intent")),
                    routing_reason=result.get("routing_reason"),
                    resolution_reason=result.get("resolution_reason"),
                    status=result.get("status"),
                    confidence=result.get("confidence"),
                    article_id=result.get("article_id"),
                    citation_ids=result.get("citation_ids", []),
                    tool_usage=result.get("tool_usage", []),
                    execution_trace=result.get("execution_trace", []),
                    summary_generation_failed=result.get(
                        "summary_generation_failed", False
                    ),
                )


            return result

        except Exception as e:
            log_event(
                "agent_error",
                agent=name,
                error=type(e).__name__
            )
            raise

    return run



class AgentState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    metadata: dict
    history: list
    email: str
    account_id: str
    classification: str
    intent: str
    routing_reason: str
    route: str
    confidence: float
    status: str
    article_id: str
    sources: list[dict]
    cited_sources: list[dict]
    citation_ids: list[int]
    resolution_reason: str
    tool_usage: list[str]
    tool_results: list[dict]
    execution_trace: list[dict]
    escalation_summary: str
    escalation_details: dict
    summary_generation_failed: bool
    preferences: str
    saved_ticket_id: str


def prepare_ticket(state: AgentState) -> dict:
    query = state["messages"][-1].content
    email = state.get("email", "")
    account_id = state.get("account_id", "cultpass")
    metadata = state.get("metadata", {})

    if not email:
        match = re.search(
            r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
            query
        )
        if match:
            email = match.group()

    history = []
    preferences = state.get("preferences", "")

    if email:
        try:
            history = load_history(email, account_id)

            if not preferences:
                for interaction in history:
                    try:
                        details = json.loads(
                            interaction.get("details") or "{}"
                        )
                        preferences = details.get("preferences", "")
                        if preferences:
                            break
                    except (ValueError, AttributeError):
                        continue

        except InfrastructureError:
            raise

        except Exception as e:
            log_event("history_error", error=type(e).__name__)

            raise PersistenceError(
                "Customer history could not be loaded"
            ) from e

    if metadata.get("preferences"):
        preferences = metadata["preferences"]

    return {
        "email": email,
        "account_id": account_id,
        "history": history,
        "preferences": preferences,
        "classification": "",
        "intent": "",
        "routing_reason": "",
        "route": "",
        "confidence": 0.0,
        "status": "pending",
        "article_id": "",
        "sources": [],
        "cited_sources": [],
        "citation_ids": [],
        "resolution_reason": "",
        "tool_usage": [],
        "tool_results": [],
        "execution_trace": [],
        "escalation_summary": "",
        "escalation_details": {},
        "summary_generation_failed": False,
        "saved_ticket_id": ""
    }


def persist_ticket(state: AgentState) -> dict:
    email = state.get("email")
    status = state.get("status")

    if not email:
        if status == "escalated":
            raise PersistenceError(
                "Cannot save escalation without customer identity"
            )

        return {"saved_ticket_id": ""}

    question = next(
        (
            message.content
            for message in reversed(state["messages"])
            if isinstance(message, HumanMessage)
        ),
        ""
    )

    answer = state["messages"][-1].content

    try:
        ticket_id = save_interaction(
            email=email,
            question=question,
            answer=answer,
            status=state["status"],
            classification=state["classification"],
            escalation_summary=state.get("escalation_summary", ""),
            preferences=state.get("preferences", ""),
            account_id=state.get("account_id", "cultpass"),
            channel=state.get("metadata", {}).get("channel", "chat")
        )

        if not ticket_id and status == "escalated":
            raise PersistenceError(
                "Escalation ticket could not be created"
            )

        log_event(
            "ticket_outcome",
            classification=state.get("classification"),
            status=status,
            confidence=state.get("confidence"),
            tool_usage=state.get("tool_usage", []),
            article_id=state.get("article_id"),
            persisted=bool(ticket_id),
            ticket_id=ticket_id
        )

        return {"saved_ticket_id": ticket_id or ""}

    except InfrastructureError as e:
        log_event("persistence_error", error=type(e).__name__)
        raise

    except Exception as e:
        log_event("persistence_error", error=type(e).__name__)

        raise PersistenceError(
            "Failed to save customer interaction"
        ) from e


def route_ticket(state: AgentState) -> str:
    return state["route"]


def route_resolution(state: AgentState) -> str:
    return state["route"]


builder = StateGraph(AgentState)

builder.add_node("prepare", prepare_ticket)
builder.add_node("supervisor", logged_agent("supervisor", supervisor_agent))
builder.add_node("knowledge", logged_agent("knowledge", knowledge_agent))
builder.add_node("operations", logged_agent("operations", operations_agent))
builder.add_node("escalation", logged_agent("escalation", escalation_agent))
builder.add_node("persist", persist_ticket)

builder.add_edge(START, "prepare")
builder.add_edge("prepare", "supervisor")

builder.add_conditional_edges(
    "supervisor",
    route_ticket,
    {
        "knowledge": "knowledge",
        "operations": "operations",
        "escalation": "escalation"
    }
)

builder.add_conditional_edges(
    "knowledge",
    route_resolution,
    {
        "finish": "persist",
        "escalation": "escalation"
    }
)

builder.add_conditional_edges(
    "operations",
    route_resolution,
    {
        "finish": "persist",
        "escalation": "escalation"
    }
)

builder.add_edge("escalation", "persist")
builder.add_edge("persist", END)

def create_orchestrator(checkpointer=None):
    if checkpointer is None:
        checkpointer = get_checkpointer()

    return builder.compile(
        checkpointer=checkpointer
    )


orchestrator = create_orchestrator()
