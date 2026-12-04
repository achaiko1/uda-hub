# UDA-Hub Architecture

## Overview

UDA-Hub is a multi-agent customer support system built using LangGraph. It processes customer tickets, retrieves relevant knowledge, performs support operations, and resolves or escalates issues.

The system follows the Supervisor architecture pattern.

## Agents

### 1. Supervisor Agent
- Classifies incoming customer tickets.
- Considers ticket content, metadata, urgency, and conversation history.
- Routes tickets to the appropriate specialized agent.

### 2. Knowledge Agent
- Retrieves relevant articles from the knowledge database.
- Generates responses grounded in retrieved articles.
- Calculates a relevance confidence score.
- Routes low-confidence or unresolved tickets to the Escalation Agent.

### 3. Operations Agent
- Handles customer-specific account and subscription requests.
- Uses account lookup and subscription lookup tools.
- Uses tool results and relevant knowledge articles to generate responses.
- Escalates issues when required information is unavailable.

### 4. Escalation Agent
- Handles urgent, unsupported, or unresolved issues.
- Generates a summary for human support.
- Marks the ticket as escalated.

## Architecture Diagram

```mermaid
flowchart TD
    A[Incoming Ticket] --> B[Load Customer History]
    B --> C[Supervisor Agent]
    C -->|General question| D[Knowledge Agent]
    C -->|Account or subscription request| E[Operations Agent]
    C -->|Urgent or unsupported| F[Escalation Agent]
    D -->|Low confidence| F
    E -->|Unable to resolve| F
    D -->|Resolved| G[Save Interaction]
    E -->|Resolved| G
    F --> G
    G --> H[Final Response]
```

## Inputs and Outputs

Inputs include customer messages, customer identifiers, session identifiers, and ticket metadata such as channel and urgency.

Outputs include a customer-facing response, issue classification, resolution status, confidence score, and an escalation summary when necessary.

## Knowledge Retrieval

The system retrieves articles from the UDA-Hub knowledge database using keyword relevance matching against article titles, content, and tags.

Relevant articles provide context for response generation. When the relevance score falls below a configured threshold, the ticket is escalated.

## Support Tools

- Account lookup: Retrieves customer information from the CultPass database.
- Subscription lookup: Retrieves subscription status, tier, and monthly quota.

Both tools validate inputs, handle database errors, and return structured results.

## Memory and State

- Execution state: LangGraph maintains information shared between agents during ticket processing.
- Short-term memory: LangGraph checkpointing preserves conversation context using a thread ID.
- Long-term memory: The database stores customer interaction history, resolved issues, and customer preferences across sessions.

Previous interactions are retrieved to support personalized responses and routing decisions.

## Logging

Structured logs record ticket classifications, routing decisions, knowledge retrieval, tool calls, confidence scores, errors, and final outcomes.

## Testing

Test cases demonstrate knowledge-based resolution, account and subscription lookup, escalation, conversation continuity, persistent customer memory, and error handling.