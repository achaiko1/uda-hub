from api.schemas import ChatResponse


def serialize_chat_response(
    session_id: str,
    state: dict,
    latency_ms: float | None = None
) -> ChatResponse:

    sources = [
        {
            "citation_id": citation_id,
            "article_id": str(source["article_id"]),
            "title": source["title"],
            "content": source["content"],
            "semantic_score": source.get("semantic_score", 0.0),
            "keyword_score": source.get("keyword_score", 0.0),
            "hybrid_score": source.get("hybrid_score", 0.0)
        }
        for citation_id, source in zip(
            state.get("citation_ids", []),
            state.get("cited_sources", []),
            strict=True
        )
    ]

    return ChatResponse(
        session_id=session_id,
        response=str(state["messages"][-1].content),
        status=state.get("status", ""),
        classification=state.get("classification", ""),
        intent=state.get("intent", ""),
        confidence=state.get("confidence", 0.0),
        tool_usage=state.get("tool_usage", []),
        citation_ids=state.get("citation_ids", []),
        resolution_reason=state.get("resolution_reason", ""),
        saved_ticket_id=state.get("saved_ticket_id", ""),
        latency_ms=(
            round(latency_ms, 2)
            if latency_ms is not None
            else None
        ),
        execution_trace=state.get("execution_trace", []),
        sources=sources
    )
