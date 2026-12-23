"""Shared state schema that flows through the LangGraph pipeline.

Every agent reads from and writes to this TypedDict. LangGraph merges
the partial dicts returned by each node into a single evolving state.
"""

from typing import TypedDict, Optional


class PipelineState(TypedDict, total=False):
    # ── Input ────────────────────────────────────────────────────────────
    issue_key: str

    # ── Agent 1: Requirement Analyst outputs ─────────────────────────────
    raw_story: dict                     # Full Jira issue JSON
    structured_requirements: str        # Parsed requirements spec
    acceptance_criteria: list[str]      # Extracted ACs
    story_classification: str           # "code_dependent" | "behavior_only"
    domain_context: list[str]           # Retrieved from requirement_knowledge

    # ── Agent 2: Codebase Analyst outputs (empty if skipped) ─────────────
    relevant_files: list[str]           # File paths from GitHub
    code_context: str                   # Summarised code understanding
    architecture_context: list[str]     # Retrieved from codebase_knowledge

    # ── Agent 3: Test Case Generator outputs ─────────────────────────────
    test_cases: list[dict]              # Generated test cases
    jira_test_keys: list[str]           # Created Jira issue keys

    # ── Metadata ─────────────────────────────────────────────────────────
    skipped_codebase: bool              # Whether Agent 2 was skipped
    errors: list[str]                   # Any errors encountered
