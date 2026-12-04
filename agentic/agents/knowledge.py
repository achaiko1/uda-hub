from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from dotenv import load_dotenv

from agentic.tools.knowledge_tools import retrieve_knowledge

load_dotenv()

CONFIDENCE_THRESHOLD = 0.4


def knowledge_agent(state: dict) -> dict:
    query = state["messages"][-1].content
    account_id = state.get("account_id")

    result = retrieve_knowledge(query, account_id)
    confidence = result.get("confidence", 0.0)

    if not result["success"] or confidence < CONFIDENCE_THRESHOLD:
        return {
            "confidence": confidence,
            "route": "escalation",
            "status": "unresolved"
        }

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

        response = llm.invoke([
            SystemMessage(content="""
You are a CultPass customer support agent.
Answer the customer's question using the provided knowledge article.
Do not invent information or promise unsupported actions.
Use conversation history when relevant.
If the article cannot resolve the issue or requires human support,
return exactly ESCALATE.
Keep your response clear and concise.
Respect the customer's stated preferences when generating responses.
"""),
            HumanMessage(content=(
                f"Customer question: {query}\n"
                f"Knowledge article: {result['content']}\n"
                f"Customer history: {state.get('history', [])}\n"
                f"Customer preferences: {state.get('preferences', '')}\n"
                f"Session messages: {state['messages'][-6:]}"
            ))
        ])

        if "ESCALATE" in response.content.upper():
            return {
                "confidence": confidence,
                "route": "escalation",
                "status": "unresolved"
            }

        return {
            "messages": [AIMessage(content=response.content)],
            "confidence": confidence,
            "article_id": result["article_id"],
            "route": "finish",
            "status": "resolved"
        }

    except Exception as e:
        print(f"Knowledge agent error: {type(e).__name__}")
        return {
            "confidence": 0.0,
            "route": "escalation",
            "status": "unresolved"
        }
