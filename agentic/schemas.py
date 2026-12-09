from typing import Literal

from pydantic import BaseModel, Field


class SupervisorDecision(BaseModel):
    route: Literal["knowledge", "operations", "escalation"]

    intent: Literal[
        "informational",
        "account_lookup",
        "transactional",
        "unsupported"
    ]

    reason: str = Field(
        description="Brief explanation of the routing decision"
    )


class KnowledgeDecision(BaseModel):
    decision: Literal["resolve", "escalate"]

    answer: str = Field(
        description="Customer-facing response"
    )

    citations: list[int] = Field(
        description="Numbers of retrieved sources supporting the answer"
    )

    reason: str = Field(
        description="Brief explanation of the resolution decision"
    )


class OperationsDecision(BaseModel):
    decision: Literal["resolve", "escalate", "clarify"]

    answer: str = Field(
        description="Customer-facing response"
    )

    reason: str = Field(
        description="Brief explanation of the operations decision"
    )


class EscalationSummary(BaseModel):
    issue: str
    relevant_context: str
    escalation_reason: str
    recommended_next_steps: list[str]
