"""
LangGraph state graph — wires agents together with conditional routing.

Flow:
  START → requirement_analyst → [router] →
     ├─ code_dependent  → codebase_analyst → test_case_generator → END
     └─ behavior_only   → test_case_generator → END
"""

import logging

from langgraph.graph import StateGraph, END

from state import AgentState
from agents.requirement_analyst import run as requirement_analyst_run
from agents.codebase_analyst import run as codebase_analyst_run
from agents.test_case_generator import run as test_case_generator_run
from orchestrator.router import route_after_requirements, route_after_codebase

logger = logging.getLogger(__name__)


def build_graph() -> StateGraph:
    """Construct and compile the QA Agent state graph."""

    graph = StateGraph(AgentState)

    # --- Nodes ---
    graph.add_node("requirement_analyst", requirement_analyst_run)
    graph.add_node("codebase_analyst", codebase_analyst_run)
    graph.add_node("test_case_generator", test_case_generator_run)

    # --- Edges ---

    # Entry point
    graph.set_entry_point("requirement_analyst")

    # After requirement analysis → conditional routing
    graph.add_conditional_edges(
        source="requirement_analyst",
        path=route_after_requirements,
        path_map={
            "codebase_analyst": "codebase_analyst",
            "test_case_generator": "test_case_generator",
            "__end__": END,
        },
    )

    # After codebase analysis → always test case generator (or end on error)
    graph.add_conditional_edges(
        source="codebase_analyst",
        path=route_after_codebase,
        path_map={
            "test_case_generator": "test_case_generator",
            "__end__": END,
        },
    )

    # After test case generation → end
    graph.add_edge("test_case_generator", END)

    return graph.compile()


# Pre-built compiled graph, importable by scripts
compiled_graph = build_graph()
