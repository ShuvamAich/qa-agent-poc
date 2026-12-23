"""
AgentState — the shared state TypedDict that flows through the LangGraph pipeline.

Every agent reads from and writes to this dict. LangGraph merges
the partial dicts returned by each node into a single evolving state.

NOTE: orchestrator/state.py contains the original Phase-1 PipelineState.
      This root-level module is the canonical import for all agents.
"""

from typing import TypedDict, Optional


class AgentState(TypedDict, total=False):
    # ── Input ────────────────────────────────────────────────────────────
    issue_key: str

    # ── Agent 1: Requirement Analyst outputs ─────────────────────────────
    structured_requirements: str         # Parsed requirements spec
    acceptance_criteria: list[str]       # Extracted ACs
    classification: str                  # "code_dependent" | "behavior_only"
    classification_reasoning: str        # Why classified that way

    # ── Agent 2: Codebase Analyst outputs (empty if skipped) ─────────────
    relevant_files: list[str]            # File paths from GitHub
    code_context: str                    # Summarised code understanding

    # ── Agent 3: Test Case Generator outputs ─────────────────────────────
    test_cases: list[dict]               # Generated test cases
    test_case_count: int                 # Number of test cases
    jira_comment_posted: bool            # Whether results were posted to Jira

    # ── Metadata ─────────────────────────────────────────────────────────
    error: Optional[str]                 # Error message if something failed
    raw_response: Optional[str]          # Raw LLM response (debug fallback)
