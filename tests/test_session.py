from agentic.workflow import orchestrator
from langchain_core.messages import HumanMessage

config = {
    "configurable": {
        "thread_id": "session-test-1"
    }
}

result = orchestrator.invoke(
    {
        "messages": [
            HumanMessage(
                content="What is my subscription status?"
            )
        ],
        "email": "bob.stone@granite.com"
    },
    config=config
)

print("First response:", result["messages"][-1].content)
print("Status:", result["status"])

result = orchestrator.invoke(
    {
        "messages": [
            HumanMessage(
                content="And what is my monthly quota?"
            )
        ]
    },
    config=config
)

print("\nSecond response:", result["messages"][-1].content)
print("Status:", result["status"])
print("Remembered email:", result["email"])
print("Total session messages:", len(result["messages"]))

snapshot = orchestrator.get_state(config)

print("\nCheckpoint tool usage:", snapshot.values["tool_usage"])
print("Checkpoint status:", snapshot.values["status"])
