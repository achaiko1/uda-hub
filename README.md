# UDA-Hub | Agentic Customer Support Platform

[![UDA-Hub CI](https://github.com/achaiko1/uda-hub/actions/workflows/ci.yml/badge.svg)](https://github.com/achaiko1/uda-hub/actions/workflows/ci.yml)

**A full-stack multi-agent AI system for grounded customer support, read-only account operations, and human escalation.**

`Python` · `LangGraph` · `OpenAI` · `FastAPI` · `React` · `TypeScript` · `SQLite` · `Docker`

UDA-Hub combines specialized agents, hybrid retrieval-augmented generation (RAG), bounded tool execution, and persistent conversation memory. A terminal-inspired dashboard exposes the latest agent decision, retrieved sources, tool execution telemetry, and resolution status. The interactive **Demo Explorer** provides synthetic customer profiles, example prompts, support articles, and benchmark results.

![UDA-Hub terminal dashboard](docs/images/dashboard.png)

*Terminal dashboard: a customer-specific operations request with agent routing and execution telemetry.*

[Quick start](#quick-start--docker) · [Demo walkthrough](#try-the-demo) · [Evaluation results](#evaluation-and-testing)

## Performance at a glance

| Metric | Result |
|---|---:|
| Automated held-out pass rate | **90% (18/20 turns)** |
| Held-out routing accuracy | **100% (19/19 scored turns)** |
| Held-out retrieval and citation hits | **100% (6/6 each)** |
| Mean held-out workflow latency | **3.23 s** |
| Deterministic regression tests | **48/48 passing** |
| Evaluation coverage | **40 scenarios / 45 turns** |

The regression suite passed on Windows and in a Linux Docker container with networking disabled. The frontend production build and lint checks passed with zero lint warnings or errors. See [the benchmark report](evaluation/BENCHMARK.md) for methodology, failure analysis, and limitations. These are small synthetic-domain benchmarks, not production accuracy guarantees.

## Quick start — Docker

Run the complete application locally. No cloud hosting, separate Python or Node.js installation, or GPU is required when using Docker.

### 1. Prerequisites

- Git
- Docker Desktop or Docker Engine with Docker Compose (on Windows, Docker Desktop with WSL 2)
- An OpenAI API key for live AI responses
- Access to this repository if it is private

Start Docker Desktop or your Docker Engine before proceeding. Verify that Docker Compose is available:

```bash
docker compose version
```

### 2. Clone the repository

```bash
git clone https://github.com/achaiko1/uda-hub.git
cd uda-hub
```

### 3. Configure API credentials

Create a file named `.env` in the repository root (next to `compose.yaml`) with the following content, replacing the placeholder with your own API key:

```dotenv
OPENAI_API_KEY=your_api_key_here
```

Never commit this file or expose your API key. Live chat requests incur API usage costs. The key is supplied to the backend at runtime.

### 4. Launch the application

```bash
docker compose up -d --build
docker compose ps
```

The first build downloads dependencies and may take several minutes. Wait until both services report `healthy`. Databases are initialized automatically with six synthetic customer profiles and 14 support articles; existing database files are preserved.

### 5. Open the dashboard

Visit **[http://localhost:8080](http://localhost:8080)** in your browser. Select **Demo Explorer**, choose a customer, start a conversation, and select an example prompt or type your own question. The first knowledge request may download the embedding model.

The API health endpoint is available at [http://localhost:8080/api/health](http://localhost:8080/api/health).

If startup fails, inspect the service logs:

```bash
docker compose logs --tail 100
```

### 6. Stop the application

```bash
docker compose down
```

Named volumes preserve database state, checkpoints, model cache and workflow logs across container recreation. To start again, run `docker compose up -d`. Do not use `docker compose down -v` unless you intentionally want to delete that state.

## Try the demo

Open **Demo Explorer** in the dashboard to select a synthetic customer and browse example questions and knowledge articles. Prompts can be edited before submission.

| Customer | Demo email | Subscription | Quota | Account blocked |
|---|---|---|---:|---|
| Alice Kingsley | `alice.kingsley@wonderland.com` | Active / Basic | 6 | Yes |
| Bob Stone | `bob.stone@granite.com` | Cancelled / Premium | 4 | No |

All six seed customer profiles are available in the explorer. These are fictional demo records, not real customer accounts.

| Capability | Example prompt |
|---|---|
| Knowledge retrieval | What should I do if I forget my password? |
| Dynamic tools | What is my subscription tier and monthly quota? |
| Human escalation | I was charged twice. Can you refund me? |
| Conversation context | What is my subscription status? Follow up with: What is my monthly quota? |
| Domain boundaries | Can you explain how black holes work? |

For Alice, a successful subscription lookup should return Basic with a monthly quota of 6. Knowledge answers should cite relevant support articles; refund requests should be recorded for human review, not execute a financial transaction. Model behavior can vary between requests.

## System architecture

```mermaid
flowchart TD
    UI[React dashboard / Demo Explorer] --> PROXY[Nginx reverse proxy]
    PROXY --> API[FastAPI REST API]
    API --> SESSION[Session token validation]
    SESSION --> PREP[Prepare ticket and load context]
    PREP --> SUP[Supervisor agent]
    SUP --> K[Knowledge agent]
    SUP --> O[Operations agent]
    SUP --> E[Escalation agent]
    K --> R[BM25 + semantic retrieval + weighted RRF]
    O --> T[Bounded read-only tool execution]
    R --> KB[(Knowledge base)]
    T --> EXT[(CultPass customer database)]
    K -->|Unresolved| E
    O -->|Unresolved| E
    K -->|Resolved| P[Persist outcome]
    O -->|Resolved or pending| P
    E --> P
    P --> CORE[(Support tickets and history)]
    SESSION -.-> MEM[(LangGraph checkpoints)]
    P --> API
```

The workflow uses GPT-4o-mini for structured decisions and response generation. The supervisor distinguishes knowledge questions, personal account lookups, and requests that require human review. Urgent metadata and capability-aware routing rules provide additional escalation safeguards.

## Core capabilities

| Component | Implementation |
|---|---|
| Agent orchestration | Four specialized agents connected through conditional LangGraph edges |
| Hybrid RAG | BM25 lexical ranking, MiniLM semantic embeddings, cosine similarity, weighted reciprocal rank fusion, retrieval threshold and cached embeddings |
| Structured decisions | Pydantic schemas for supervisor routing, knowledge responses and operations decisions |
| Dynamic tools | Model-selected account and subscription lookups, allowlisted tools, argument validation, duplicate-call prevention and bounded iterations |
| Session memory | SQLite-backed LangGraph checkpoints and persistent support ticket history |
| API | FastAPI health, session creation, chat and session history endpoints; bearer session tokens |
| Observability | Latest agent route, citations, tool latency, execution trace, ticket references and structured JSONL logs |
| Frontend | React and TypeScript terminal-inspired dashboard with interactive Demo Explorer |
| Deployment | Docker Compose, CPU-only PyTorch backend, multi-stage Nginx frontend and persistent volumes |
| Verification | Deterministic regression tests, development and held-out evaluations, GitHub Actions CI workflow |

## Local development

Tested with Python 3.13 and Node.js 26. Use a virtual environment and create the `.env` file described above.

```bash
python -m pip install -r requirements.txt
python -m scripts.init_databases
python -m uvicorn api.main:app --reload
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. The Vite development proxy forwards API requests to the local backend on port 8000.

The original setup notebooks are retained for reference. They reset databases when rerun; prefer the non-destructive initializer.

## Evaluation and testing

The evaluation dataset contains 22 development scenarios (25 turns) and 18 held-out scenarios (20 turns). Development cases were used for iterative optimization; held-out cases were excluded from live tuning.

| Metric | Development | Held-out |
|---|---:|---:|
| Overall automated pass rate | 24/25 (96%) | 18/20 (90%) |
| Routing | 25/25 | 19/19 |
| Retrieval hits | 6/6 | 6/6 |
| Citation hits | 6/6 | 6/6 |
| Tool selection | 12/12 | 8/9 |
| Tool data | 12/12 | 8/9 |
| Resolution outcomes | 24/25 | 18/19 |
| Ticket persistence checks | 5/5 | 4/4 |
| Mean workflow latency | 3.47 s | 3.23 s |
| P95 workflow latency | 4.96 s | 4.91 s |
| Execution errors | 0 | 0 |

Metrics use applicable turns only. Original evaluation reports and development iterations are retained in [`evaluation/`](evaluation/). One held-out failure was a keyword-grading false negative on manual inspection; the official automated score remains 90%. Another failure involved contextual tool execution on a follow-up question.

### Deterministic tests (no paid LLM calls)

```bash
docker build -t udahub-backend:local .
docker run --rm --network none -e OPENAI_API_KEY=ci-placeholder udahub-backend:local python -m unittest tests.test_structured_outputs tests.test_tool_execution tests.test_reliability tests.test_api -v
```

Validate evaluation datasets without running live inference:

```bash
python -m evaluation.runner --split development --dry-run
python -m evaluation.runner --split held_out --dry-run
```

Run live evaluations after initializing the seed databases and configuring a valid API key (paid requests):

```bash
python -m evaluation.runner --split development
python -m evaluation.runner --split held_out
```

Frontend verification (from `frontend/`):

```bash
npm ci
npm run lint
npm run build
```

The [CI workflow](.github/workflows/ci.yml) is configured to build and test the backend with networking disabled during deterministic tests and dataset validation, and lint, compile and build the frontend. The first hosted GitHub Actions workflow passed on commit `7fc62be`, validating the backend regression suite, evaluation datasets, frontend linting and TypeScript compilation, and both Docker image builds.

## Screenshots

### Demo Explorer
Provides synthetic customer fixtures, seeded account states, and guided prompts so recruiters can interact with the system immediately.

![UDA-Hub demo explorer overview](docs/images/demo-explorer-overview.png)

### Capability walkthrough
Highlights example prompts for knowledge retrieval, dynamic tools, escalation, and conversation memory.

![UDA-Hub demo explorer capabilities](docs/images/demo-explorer-capabilities.png)

### Knowledge retrieval and citation tracing
Demonstrates a retrieval-backed answer with source citation, inspector metadata, and retrieved article visibility.

![UDA-Hub knowledge retrieval](docs/images/knowledge-retrieval.png)

## Repository structure

```text
agentic/
  agents/              Supervisor, knowledge, operations, escalation
  tools/               Retrieval, embeddings, memory, tool execution
  workflow.py          LangGraph orchestration
  checkpointing.py     Persistent graph state
  schemas.py           Structured decisions
  session_manager.py   Session workflow invocation
api/                   FastAPI endpoints, schemas and session storage
frontend/              React dashboard, Demo Explorer and Nginx
data/
  models/              SQLAlchemy models
  external/            Synthetic JSONL seed data
  core/                Runtime support database location
scripts/               Non-destructive database initializer and notebooks
evaluation/            Dataset, runner, benchmark report and results
tests/                 Regression and integration tests
.github/workflows/     GitHub Actions CI configuration
compose.yaml           Full-stack container orchestration
```

## Scope and limitations

- This is a local portfolio demo using synthetic data, not a production customer support service.
- Session tokens protect individual sessions, but entering a customer email does not prove ownership of that identity. Real identity verification is not implemented.
- Tools are read-only. Escalation records a local ticket rather than contacting a live support team.
- The evaluation is small and manually constructed; keyword and citation checks are limited proxies for semantic correctness. Held-out cases were not independently authored or blinded.
- A single held-out cross-account scenario passed its boundary and disclosure-proxy checks; this is not a comprehensive security audit.
- Contextual tool selection and conservative escalation can still cause failures. Latency varies with model and network conditions.
- The Compose deployment is designed for a local, single-backend environment. It is not a hardened public hosting configuration.

## Project origin and attribution

This project originated from the Udacity UDA-Hub customer support project and was extended as a portfolio implementation. The extensions include hybrid RAG, structured decisions, dynamic tool execution safeguards, persistent session APIs, an interactive frontend, benchmark infrastructure, deterministic initialization, Docker packaging and CI configuration.

Original starter materials remain subject to their applicable terms. Publication permissions must be verified before publicly distributing the repository.
