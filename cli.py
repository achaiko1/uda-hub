from uuid import uuid4
from dotenv import load_dotenv
from langchain_core.messages import HumanMessage

from agentic.workflow import orchestrator
from agentic.session_manager import (
    invoke_session,
    SessionIdentityError
)

load_dotenv()


def main():
    print("Welcome to UDA-Hub Customer Support")
    print("Type 'exit' to end the conversation.\n")

    email = input("Registered email: ").strip()
    preferences = input("Response preferences (optional): ").strip()

    config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    while True:
        question = input("\nCustomer: ").strip()

        if question.lower() in {"exit", "quit", "q"}:
            print("Goodbye!")
            break

        if not question:
            continue

        try:
            result = invoke_session(
                orchestrator=orchestrator,
                data={
                    "messages": [
                        HumanMessage(content=question)
                    ],
                    "metadata": {
                        "channel": "chat",
                        "preferences": preferences
                    }
                },
                config=config,
                email=email
            )

        except SessionIdentityError as e:
            print(f"Session error: {e}")
            continue


        print("\nAssistant:", result["messages"][-1].content)
        print("Status:", result["status"])
        print("Classification:", result["classification"])
        print("Confidence:", result["confidence"])

        if result.get("tool_usage"):
            print("Tools used:", result["tool_usage"])

        if result.get("escalation_summary"):
            print("\nEscalation summary:")
            print(result["escalation_summary"])

        if result.get("saved_ticket_id"):
            print("Saved ticket:", result["saved_ticket_id"])


if __name__ == "__main__":
    main()
