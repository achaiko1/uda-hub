from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv

load_dotenv()


def supervisor_agent(state: dict) -> dict:
    message = state["messages"][-1].content
    metadata = state.get("metadata", {})
    history = state.get("history", [])

    if str(metadata.get("urgency", "")).lower() in {
        "high", "critical"
    }:
        return {
            "classification": "urgent",
            "route": "escalation"
        }

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

    prompt = SystemMessage(content="""
You are a customer support ticket classifier for CultPass.

Classify the customer request into exactly one category:

knowledge: General questions about subscriptions, reservations,
billing policies, login issues, or app troubleshooting.

operations: Customer-specific account lookups, blocked account
status, subscription status, tier, or monthly quota.

escalation: Refund requests, serious complaints, urgent issues,
unsupported requests, or problems requiring human intervention.

Return only one word:
knowledge, operations, or escalation.
""")

    try:
        response = llm.invoke([
            prompt,
            HumanMessage(content=(
                f"Customer message: {message}\n"
                f"Metadata: {metadata}\n"
                f"Customer history: {history}\n"
                f"Customer preferences: {state.get('preferences', '')}\n"
                f"Session messages: {state['messages'][-6:]}"
            ))
        ])

        route = response.content.strip().lower()

        if route not in {
            "knowledge", "operations", "escalation"
        }:
            route = "escalation"

        return {
            "classification": route,
            "route": route
        }

    except Exception as e:
        print(f"Supervisor error: {type(e).__name__}: {e}")
        return {
            "classification": "error",
            "route": "escalation"
        }
