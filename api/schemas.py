from pydantic import BaseModel, Field, ConfigDict


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str


class SessionRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    email: str = Field(
        min_length=3,
        max_length=254
    )


class SessionResponse(BaseModel):
    session_id: str
    access_token: str


class ChatRequest(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    session_id: str
    message: str = Field(
        min_length=1,
        max_length=4000
    )


class ToolExecutionTrace(BaseModel):
    iteration: int
    tool: str
    success: bool
    latency_ms: float
    error: str | None = None


class SourceCitation(BaseModel):
    citation_id: int
    article_id: str
    title: str
    content: str
    semantic_score: float = 0.0
    keyword_score: float = 0.0
    hybrid_score: float = 0.0


class ChatResponse(BaseModel):
    session_id: str
    response: str
    status: str
    classification: str
    intent: str = ""
    confidence: float = 0.0

    tool_usage: list[str] = Field(
        default_factory=list
    )

    citation_ids: list[int] = Field(
        default_factory=list
    )

    execution_trace: list[ToolExecutionTrace] = Field(
        default_factory=list
    )

    sources: list[SourceCitation] = Field(
        default_factory=list
    )

    resolution_reason: str = ""
    saved_ticket_id: str = ""
    latency_ms: float | None = None


class SessionMessage(BaseModel):
    role: str
    content: str


class SessionHistoryResponse(BaseModel):
    session_id: str
    messages: list[SessionMessage] = Field(
        default_factory=list
    )
    message_count: int = 0
    status: str = ""
    classification: str = ""
    saved_ticket_id: str = ""
    last_response: ChatResponse | None = None
