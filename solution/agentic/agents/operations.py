import re

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage
from dotenv import load_dotenv

from agentic.tools.support_tools import lookup_account, check_subscription
from agentic.tools.knowledge_tools import retrieve_knowledge

load_dotenv()


def operations_agent(state: dict) -> dict:
    query = state["messages"][-1].content
    email = state.get("email")
    tool_usage = []

    if not email:
        match = re.search(
            r"[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}",
            query
        )
        if match:
            email = match.group()

    if not email:
        return {
            "messages": [
                AIMessage(content="Please provide your registered email address.")
            ],
            "status": "pending",
            "route": "finish",
            "confidence": 0.0,
            "tool_usage": tool_usage
        }

    account = lookup_account(email)
    tool_usage.append("lookup_account")

    subscription = check_subscription(email)
    tool_usage.append("check_subscription")

    if not account["success"] or not subscription["success"]:
        return {
            "status": "unresolved",
            "route": "escalation",
            "confidence": 0.0,
            "tool_usage": tool_usage
        }

    article_query = (
        "blocked account access"
        if account["is_blocked"]
        else "subscription status membership quota"
    )

    article = retrieve_knowledge(
        article_query,
        state.get("account_id")
    )

    try:
        llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

        response = llm.invoke([
            SystemMessage(content="""
You are a CultPass customer support operations agent.
Answer using the provided database results and knowledge article.
Use actual database values for customer-specific information.
Do not invent information or claim to have modified anything.
If the issue requires human intervention, return exactly ESCALATE.
Keep your response concise.
Respect the customer's stated preferences when generating responses.
"""),
            HumanMessage(content=(
                f"Customer question: {query}\n"
                f"Account information: {account}\n"
                f"Subscription information: {subscription}\n"
                f"Knowledge article: {article.get('content', '')}\n"
                f"Customer history: {state.get('history', [])}\n"
                f"Customer preferences: {state.get('preferences', '')}\n"
                f"Session messages: {state['messages'][-6:]}"
            ))
        ])

        if "ESCALATE" in response.content.upper():
            return {
                "status": "unresolved",
                "route": "escalation",
                "confidence": 0.0,
                "tool_usage": tool_usage
            }

        return {
            "messages": [AIMessage(content=response.content)],
            "email": email,
            "status": "resolved",
            "route": "finish",
            "confidence": 1.0,
            "tool_usage": tool_usage
        }

    except Exception as e:
        print(f"Operations agent error: {type(e).__name__}")

        return {
            "status": "unresolved",
            "route": "escalation",
            "confidence": 0.0,
            "tool_usage": tool_usage
        }
