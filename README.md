# QA Agent PoC

A multi-agent system that automatically generates manual test cases from Jira stories using LangGraph, OpenAI, and a persistent memory layer.

## Architecture

```
┌─────────────┐     ┌──────────────────────┐     ┌───────────────────┐     ┌──────────────────────┐
│  Jira Poller │────▶│  Requirement Analyst  │────▶│  Codebase Analyst │────▶│  Test Case Generator │
│  (trigger)   │     │      (Agent 1)        │     │    (Agent 2)      │     │      (Agent 3)       │
└─────────────┘     └──────────────────────┘     └───────────────────┘     └──────────────────────┘
                              │                            │                          │
                              │ classification             │ conditional              │ posts results
                              ▼                            │ (code_dependent only)    ▼
                        ┌──────────┐                       │                    ┌──────────┐
                        │  Router  │───────────────────────┘                    │   Jira   │
                        └──────────┘                                           └──────────┘
                              │
                              │ behavior_only → skips Agent 2
                              ▼
                     ┌──────────────────────┐
                     │  Test Case Generator  │
                     └──────────────────────┘
```

### Agent Pipeline

| Agent | Role | Input | Output |
|-------|------|-------|--------|
| **Requirement Analyst** | Fetches Jira issue, queries domain memory, produces structured requirements + classification | Issue key | Structured requirements, acceptance criteria, classification (`code_dependent` / `behavior_only`) |
| **Codebase Analyst** | Searches GitHub for relevant code, enriches with architecture context | Structured requirements | Code context summary, relevant file paths |
| **Test Case Generator** | Generates manual test cases using all context, posts as Jira comment | Requirements + code context | Test cases (JSON + Jira comment) |

### Conditional Routing

The router checks the **classification** from Agent 1:
- `code_dependent` → Agent 2 (Codebase Analyst) → Agent 3 (Test Case Generator)
- `behavior_only` → Agent 3 directly (skips code analysis)

## Project Structure

```
qa-agent-poc/
├── agents/                  # Agent implementations
│   ├── requirement_analyst.py
│   ├── codebase_analyst.py
│   └── test_case_generator.py
├── memory/                  # Knowledge/memory layer
│   ├── collections.py       # ChromaDB collection definitions
│   └── seed_data/           # Initial knowledge base
│       ├── domain_glossary.json
│       ├── architecture.md
│       └── test_patterns.json
├── orchestrator/            # LangGraph wiring
│   ├── graph.py             # State graph definition
│   └── router.py            # Conditional routing logic
├── prompts/                 # System prompts (markdown)
│   ├── requirement_analyst.md
│   ├── classifier.md
│   ├── codebase_analyst.md
│   └── test_case_generator.md
├── scripts/                 # Entry points
│   ├── run.py               # Single issue runner
│   ├── poll.py              # Continuous Jira poller
│   └── seed_memory.py       # Populate knowledge base
├── tools/                   # External integrations
│   ├── jira_tools.py
│   ├── github_tools.py
│   └── memory_tools.py
├── trigger/                 # Trigger mechanisms
│   └── poller.py            # JQL-based Jira watcher
├── config.py                # Settings (from env vars)
├── state.py                 # AgentState TypedDict
├── llm.py                   # OpenAI wrapper
├── requirements.txt
└── .env.example
```

## Setup

### 1. Clone & Install

```bash
cd qa-agent-poc
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# Edit .env with your credentials
```

Required environment variables:
- `OPENAI_API_KEY` — OpenAI API key
- `JIRA_URL` — Jira instance URL (e.g. `https://jira.example.com`)
- `JIRA_EMAIL` — Jira account email
- `JIRA_API_TOKEN` — Jira API token
- `JIRA_PROJECT` — Jira project key (e.g. `ECP`)
- `GITHUB_TOKEN` — GitHub personal access token
- `GITHUB_REPO` — Repository (e.g. `org/repo-name`)

### 3. Seed the Knowledge Base

```bash
python scripts/seed_memory.py
```

This populates ChromaDB with domain glossary, architecture context, and test patterns.

## Usage

### Single Issue

```bash
python scripts/run.py ECP-1234
```

Processes one Jira issue end-to-end and prints the results.

### Continuous Poller

```bash
# Default: poll every 5 minutes
python scripts/poll.py

# Custom interval (60 seconds)
python scripts/poll.py --interval 60
```

The poller watches for Jira issues labelled `qa-agent-ready` and processes them automatically. Processed issues get the `qa-agent-done` label.

### Trigger Convention

1. Add the label `qa-agent-ready` to any Jira story.
2. The poller picks it up, runs the agent pipeline.
3. Test cases are posted as a comment on the issue.
4. The label `qa-agent-done` is added automatically.

## Customisation

### System Prompts
Edit the markdown files in `prompts/` to adjust agent behaviour, output format, or domain-specific instructions.

### Knowledge Base
Add/update files in `memory/seed_data/` and re-run `seed_memory.py`. The agents use this context for domain-aware test generation.

### Classification Rules
Edit `prompts/classifier.md` to adjust how stories are routed (code_dependent vs behavior_only).

## Tech Stack

- **LangGraph** — Agent orchestration with conditional routing
- **OpenAI GPT-4** — LLM for analysis and generation
- **ChromaDB** — Vector memory / knowledge base
- **Jira REST API** — Issue tracking integration
- **GitHub REST API** — Code search and file retrieval
- **Python 3.11+** / **asyncio** — Runtime
