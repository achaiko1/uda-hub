# UDA-Hub — Universal Decision Agent

## Overview

UDA-Hub is a multi-agent customer support automation system built using Python, LangGraph, OpenAI and SQLite. It classifies customer tickets, retrieves relevant knowledge, performs support operations, and resolves or escalates customer issues.

## Features

- Four specialized agents: Supervisor, Knowledge, Operations and Escalation.
- Conditional ticket routing based on content and metadata.
- Knowledge base containing 14 support articles.
- Keyword-based knowledge retrieval with confidence scoring.
- Account and subscription lookup tools.
- Short-term session memory using LangGraph checkpointing.
- Persistent customer history and preferences using SQLite.
- Structured JSONL logging.
- Interactive command-line interface.
- Seven automated integration tests.

## Environment

Developed and tested using Python 3.13.7.

Install dependencies from the solution directory:

```bash
pip install -r requirements.txt
```

## API Configuration

Create a `.env` file inside the solution directory:

```env
OPENAI_API_KEY=your_api_key
```

If using a Udacity/Vocareum API key, also include:

```env
OPENAI_BASE_URL=https://openai.vocareum.com/v1
```

## Database Setup

Run the following notebooks in order using the configured Python environment:

1. `01_external_db_setup.ipynb`
2. `02_core_db_setup.ipynb`

These notebooks initialize and populate the CultPass and UDA-Hub databases.

Run the setup notebooks before launching the application for the first time. Rerunning them resets existing database contents.

## Running the Application

From the solution directory:

```bash
python 03_agentic_app.py
```

Example registered customer:

`bob.stone@granite.com`

Example questions:

- How do I reset my password?
- How do I reserve an event?
- What is my subscription status?
- And what is my monthly quota?
- I was charged twice and want a refund.

Type `exit` to end the conversation.

## Running Tests

```bash
python test_workflow.py
```

The seven integration tests cover knowledge retrieval, support operations, escalation, metadata-based routing, tool validation, persistent memory, and session memory.

Additional session demonstration:

```bash
python test_session.py
```

Tests require valid API credentials and initialized databases.

## Logging

Structured logs are automatically generated in:

`logs/workflow.jsonl`

Logs include timestamps, agent decisions, routing choices, confidence scores, tool usage and ticket outcomes.

## Architecture

Detailed architecture documentation and the workflow diagram are available in:

`agentic/design/README.md`

## Implementation Notes

The system uses a custom LangGraph workflow following the Supervisor architecture pattern. Knowledge retrieval uses keyword matching against database articles. Low-confidence or unsupported requests are escalated for human review.

Customer preferences and interaction history are stored in the existing UDA-Hub database. Session memory is maintained through LangGraph thread identifiers.

This application is a simulated customer support environment. Customer identification uses registered email addresses, and escalation is recorded locally rather than transmitted to an external support platform.