#!/usr/bin/env python3
"""
Run the QA Agent for a single Jira issue.

Usage:
    python scripts/run.py ECP-1234
"""

import asyncio
import json
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings  # noqa: E402
from orchestrator.graph import compiled_graph  # noqa: E402
from trigger.poller import create_initial_state  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("qa-agent")


async def main(issue_key: str) -> None:
    logger.info("=" * 60)
    logger.info("QA Agent — Single Issue Run")
    logger.info("Issue: %s", issue_key)
    logger.info("Project: %s", settings.jira_project)
    logger.info("Post results to Jira: %s", settings.jira_post_results)
    logger.info("=" * 60)

    state = create_initial_state(issue_key)
    final_state = await compiled_graph.ainvoke(state)

    # Print summary
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    print(f"Issue:            {issue_key}")
    print(f"Classification:   {final_state.get('classification', 'N/A')}")
    print(f"Reasoning:        {final_state.get('classification_reasoning', 'N/A')}")
    print(f"Test cases:       {final_state.get('test_case_count', 0)}")
    print(f"Posted to Jira:   {final_state.get('jira_comment_posted', False)}")

    if final_state.get("error"):
        print(f"\n⚠️  ERROR: {final_state['error']}")
        if final_state.get("raw_response"):
            # Dump raw response for debugging
            dump_path = f"cache/{issue_key}_raw_response.txt"
            with open(dump_path, "w") as f:
                f.write(final_state["raw_response"])
            print(f"    Raw response dumped to: {dump_path}")
            print(f"    First 300 chars: {final_state['raw_response'][:300]}")

    if final_state.get("test_cases"):
        print("\nTest Cases:")
        print(json.dumps(final_state["test_cases"], indent=2))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python scripts/run.py <ISSUE_KEY>")
        print("Example: python scripts/run.py ECP-1234")
        sys.exit(1)

    asyncio.run(main(sys.argv[1]))
