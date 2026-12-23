"""
Router — decides the next step in the LangGraph state graph.

The classification field in state determines whether the codebase analyst
runs (code_dependent) or is skipped (behavior_only).
"""

import logging

from state import AgentState

logger = logging.getLogger(__name__)


def route_after_requirements(state: AgentState) -> str:
    """
    Conditional edge after the Requirement Analyst node.

    Returns the name of the next node:
      - "codebase_analyst"  → code_dependent stories
      - "test_case_generator" → behavior_only stories (skip code analysis)
      - "__end__" → if there was an error
    """
    if state.get("error"):
        logger.error("Router: error detected — %s. Ending.", state["error"])
        return "__end__"

    classification = state.get("classification", "code_dependent")
    logger.info("Router: classification = %s", classification)

    if classification == "code_dependent":
        return "codebase_analyst"
    else:
        return "test_case_generator"


def route_after_codebase(state: AgentState) -> str:
    """
    Conditional edge after the Codebase Analyst node.
    Always proceeds to test case generator (or ends on error).
    """
    if state.get("error"):
        logger.error("Router: error after codebase analysis — %s. Ending.", state["error"])
        return "__end__"

    return "test_case_generator"
