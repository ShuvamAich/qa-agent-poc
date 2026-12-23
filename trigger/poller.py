"""
Jira Poller — periodically checks for new/updated issues that need
test case generation.

Uses JQL to find issues with a specific label (e.g. "qa-agent-ready")
that haven't been processed yet. Marks processed issues by adding a
"qa-agent-done" label.
"""

import asyncio
import logging
from datetime import datetime, timezone

from config import settings, POLL_JQL
from state import AgentState
from tools.jira_tools import search_issues, update_issue_labels

logger = logging.getLogger(__name__)

# Label used to mark issues that have already been processed.
DONE_LABEL = "qa-agent-done"


async def find_pending_issues() -> list[str]:
    """
    Query Jira for issues matching POLL_JQL that haven't been processed yet.

    The base JQL comes from config (defaults to: current user's stories in
    the active sprint).  We append a NOT-label clause so issues already
    tagged 'qa-agent-done' are skipped.

    Returns a list of issue keys.
    """
    jql = (
        f'{POLL_JQL} '
        f'AND labels != "{DONE_LABEL}" '
        f'ORDER BY updated DESC'
    )
    logger.info("Poller: searching with JQL: %s", jql)
    issues = await search_issues(jql=jql, max_results=10)
    return [issue["key"] for issue in issues]


async def mark_as_processed(issue_key: str) -> None:
    """Add the 'qa-agent-done' label to indicate the issue has been processed."""
    await update_issue_labels(issue_key=issue_key, add_labels=[DONE_LABEL])
    logger.info("Poller: marked %s as processed", issue_key)


def create_initial_state(issue_key: str) -> AgentState:
    """Create a fresh AgentState for a given issue key."""
    return AgentState(
        issue_key=issue_key,
        classification="",
        classification_reasoning="",
        structured_requirements="",
        acceptance_criteria=[],
        code_context="",
        relevant_files=[],
        test_cases=[],
        test_case_count=0,
        jira_comment_posted=False,
        error=None,
        raw_response=None,
    )


async def poll_once(graph) -> list[dict]:
    """
    Run one polling cycle:
    1. Find pending issues.
    2. Run the graph for each.
    3. Mark them as processed.

    Returns a list of result summaries.
    """
    results = []
    pending = await find_pending_issues()

    if not pending:
        logger.info("Poller: no pending issues found.")
        return results

    logger.info("Poller: found %d pending issue(s): %s", len(pending), pending)

    for issue_key in pending:
        logger.info("Poller: processing %s", issue_key)
        initial_state = create_initial_state(issue_key)

        try:
            final_state = await graph.ainvoke(initial_state)
            summary = {
                "issue_key": issue_key,
                "classification": final_state.get("classification"),
                "test_case_count": final_state.get("test_case_count", 0),
                "jira_comment_posted": final_state.get("jira_comment_posted", False),
                "error": final_state.get("error"),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            results.append(summary)

            if not final_state.get("error"):
                await mark_as_processed(issue_key)
            else:
                logger.error("Poller: error processing %s — %s", issue_key, final_state["error"])

        except Exception:
            logger.exception("Poller: unhandled exception processing %s", issue_key)
            results.append({
                "issue_key": issue_key,
                "error": "Unhandled exception",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            })

    return results


async def poll_loop(graph, interval_seconds: int = 300) -> None:
    """
    Continuous polling loop. Runs poll_once every `interval_seconds`.
    Default: every 5 minutes.
    """
    logger.info("Poller: starting continuous poll loop (interval=%ds)", interval_seconds)
    while True:
        try:
            results = await poll_once(graph)
            for r in results:
                logger.info("Poller result: %s", r)
        except Exception:
            logger.exception("Poller: error in poll cycle")

        await asyncio.sleep(interval_seconds)
