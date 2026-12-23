"""
Agent 1 — Requirement Analyst
Fetches the Jira issue, queries memory for domain context, and produces
a structured requirements specification with classification.
"""

import json
import logging
from pathlib import Path

from config import settings
from state import AgentState
from llm import call_llm
from tools.jira_tools import fetch_issue
from tools.memory_tools import query_memory

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "requirement_analyst.md").read_text()


async def run(state: AgentState) -> AgentState:
    """
    Entry-point called by the orchestrator graph.

    1. Fetch Jira issue details.
    2. Retrieve domain context from memory.
    3. Ask the LLM to produce structured requirements + classification.
    4. Store results in state and return.
    """
    issue_key = state["issue_key"]
    logger.info("RequirementAnalyst: processing %s", issue_key)

    # --- 1. Fetch Jira issue ---
    issue = await fetch_issue(issue_key)
    if not issue:
        state["error"] = f"Could not fetch Jira issue {issue_key}"
        return state

    summary = issue.get("summary", "")
    description = issue.get("description", "") or ""
    # components are returned as plain strings from jira_tools.fetch_issue
    components = issue.get("components", [])
    labels = issue.get("labels", [])

    # --- 2. Domain context from memory ---
    memory_query = f"{summary} {' '.join(components)} {' '.join(labels)}"
    domain_context = await query_memory(
        collection="domain_glossary",
        query=memory_query,
        top_k=5,
    )
    architecture_context = await query_memory(
        collection="architecture",
        query=memory_query,
        top_k=3,
    )

    # --- 3. Build LLM prompt ---
    user_message = f"""## Jira Issue: {issue_key}

**Summary:** {summary}

**Description:**
{description}

**Components:** {', '.join(components) if components else 'None'}
**Labels:** {', '.join(labels) if labels else 'None'}

## Domain Context (from knowledge base)
{json.dumps(domain_context, indent=2) if domain_context else 'No domain context available.'}

## Architecture Context
{json.dumps(architecture_context, indent=2) if architecture_context else 'No architecture context available.'}

Produce the structured requirements specification as described in your instructions."""

    response = await call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_message=user_message,
        temperature=0.2,
    )

    # --- 4. Parse response and update state ---
    from agents.json_parser import extract_json
    result = extract_json(response)

    if not result or not isinstance(result, dict):
        state["error"] = "RequirementAnalyst returned non-JSON response."
        state["raw_response"] = response
        return state

    state["structured_requirements"] = result.get("structured_requirements", "")
    state["acceptance_criteria"] = result.get("acceptance_criteria", [])
    state["classification"] = result.get("story_classification", "code_dependent")
    state["classification_reasoning"] = result.get("classification_reasoning", "")

    logger.info(
        "RequirementAnalyst: classified %s as %s",
        issue_key,
        state["classification"],
    )
    return state
