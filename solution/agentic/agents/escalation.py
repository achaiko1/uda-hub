from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from dotenv import load_dotenv

load_dotenv()


def escalation_agent(state: dict) -> dict:
    query = state["messages"][-1].content

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

        response = llm.invoke([
            SystemMessage(content="""
You are a CultPass support escalation agent.
Generate a concise summary for human support.

Include:
- The customer's issue
- Relevant context
- Why human intervention is needed
- Recommended next steps

Do not invent information or claim actions were completed.
"""),
            HumanMessage(content=(
                f"Customer issue: {query}\n"
                f"Classification: {state.get('classification')}\n"
                f"Metadata: {state.get('metadata', {})}\n"
                f"Confidence: {state.get('confidence', 0.0)}\n"
                f"Tools used: {state.get('tool_usage', [])}\n"
                f"Customer history: {state.get('history', [])}\n"
                f"Customer preferences: {state.get('preferences', '')}\n"
                f"Session messages: {state['messages'][-6:]}"
            ))
        ])

        summary = response.content

    except Exception as e:
        print(f"Escalation agent error: {type(e).__name__}")
        summary = f"Customer requires human support: {query}"

    return {
        "messages": [
            AIMessage(content=(
                "Your issue requires further assistance from "
                "our human support team. Your ticket has been "
                "marked for escalation."
            ))
        ],
        "escalation_summary": summary,
        "status": "escalated",
        "route": "finish"
    }
