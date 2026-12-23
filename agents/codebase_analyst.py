"""
Agent 2 — Codebase Analyst (conditional)
Runs ONLY when classification == 'code_dependent'.
Searches GitHub for relevant code and architecture context, then
produces a code-context summary for the test case generator.
"""

import json
import logging
from pathlib import Path

from config import settings
from state import AgentState
from llm import call_llm
from tools.github_tools import search_code, get_file_content
from tools.memory_tools import query_memory

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = (Path(__file__).resolve().parent.parent / "prompts" / "codebase_analyst.md").read_text()


def _build_search_queries(state: AgentState) -> list[str]:
    """Derive a small set of GitHub code search queries from the requirements."""
    queries = []
    # Use key terms from the requirements
    reqs = state.get("structured_requirements", "")
    # Pull out likely code identifiers (endpoints, function names, etc.)
    for keyword_source in [reqs, state.get("issue_key", "")]:
        # Simple heuristic: words that look like paths, endpoints, or class names
        tokens = keyword_source.split()
        for t in tokens:
            if "/" in t or "." in t or t[0:1].isupper():
                queries.append(t)
    # Always search for the issue key itself (might be in comments)
    queries.append(state["issue_key"])
    # De-dup and limit
    seen = set()
    unique: list[str] = []
    for q in queries:
        if q.lower() not in seen:
            seen.add(q.lower())
            unique.append(q)
    return unique[:5]


async def run(state: AgentState) -> AgentState:
    """
    Entry-point called by the orchestrator graph (conditional branch).

    1. Derive search queries from the requirements.
    2. Search GitHub for relevant code.
    3. Fetch the most relevant files.
    4. Query architecture memory.
    5. Ask LLM to produce a code-context summary.
    """
    issue_key = state["issue_key"]
    logger.info("CodebaseAnalyst: analysing code for %s", issue_key)

    # --- 1. Derive search queries ---
    queries = _build_search_queries(state)
    logger.info("CodebaseAnalyst: search queries = %s", queries)

    # --- 2. Search GitHub ---
    all_hits: list[dict] = []
    for q in queries:
        hits = await search_code(query=q, repo=settings.github_repo)
        all_hits.extend(hits)

    # De-dup by file path, keep top 5 by score
    seen_paths: set[str] = set()
    unique_hits: list[dict] = []
    for hit in sorted(all_hits, key=lambda h: h.get("score", 0), reverse=True):
        path = hit.get("path", "")
        if path and path not in seen_paths:
            seen_paths.add(path)
            unique_hits.append(hit)
        if len(unique_hits) >= 5:
            break

    # --- 3. Fetch file contents ---
    file_contents: list[dict] = []
    for hit in unique_hits:
        content = await get_file_content(
            repo=settings.github_repo,
            path=hit["path"],
            ref=settings.github_default_branch,
        )
        if content:
            # Truncate to ~200 lines to stay within context budget
            lines = content.split("\n")
            truncated = "\n".join(lines[:200])
            if len(lines) > 200:
                truncated += f"\n... ({len(lines) - 200} lines truncated)"
            file_contents.append({"path": hit["path"], "content": truncated})

    # --- 4. Architecture context from memory ---
    arch_context = await query_memory(
        collection="architecture",
        query=state.get("structured_requirements", ""),
        top_k=3,
    )

    # --- 5. Build LLM prompt ---
    files_block = ""
    for fc in file_contents:
        files_block += f"\n### {fc['path']}\n```\n{fc['content']}\n```\n"

    user_message = f"""## Requirements for {issue_key}

{state.get('structured_requirements', 'No structured requirements available.')}

## Acceptance Criteria
{json.dumps(state.get('acceptance_criteria', []), indent=2)}

## Code Files Found
{files_block if files_block else 'No code files were found via GitHub search.'}

## Architecture Context (from knowledge base)
{json.dumps(arch_context, indent=2) if arch_context else 'No architecture context available.'}

Produce the code-context summary as described in your instructions."""

    response = await call_llm(
        system_prompt=SYSTEM_PROMPT,
        user_message=user_message,
        temperature=0.2,
    )

    # --- 6. Parse and store ---
    from agents.json_parser import extract_json
    result = extract_json(response)

    if not result or not isinstance(result, dict):
        logger.warning("CodebaseAnalyst: could not parse JSON, storing raw response as code_context.")
        state["code_context"] = response or ""
        return state

    state["relevant_files"] = result.get("relevant_files", [])
    state["code_context"] = result.get("code_context", "")

    logger.info(
        "CodebaseAnalyst: found %d relevant files for %s",
        len(state.get("relevant_files", [])),
        issue_key,
    )
    return state
