#!/usr/bin/env python3
"""
Start the continuous Jira poller for the QA Agent.

Usage:
    python scripts/poll.py                  # default 5-minute interval
    python scripts/poll.py --interval 60    # 60-second interval
"""

import asyncio
import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from config import settings  # noqa: E402
from orchestrator.graph import compiled_graph  # noqa: E402
from trigger.poller import poll_loop  # noqa: E402

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("qa-agent-poller")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="QA Agent — Jira Poller")
    parser.add_argument(
        "--interval",
        type=int,
        default=300,
        help="Polling interval in seconds (default: 300 = 5 minutes)",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()

    logger.info("=" * 60)
    logger.info("QA Agent — Continuous Poller")
    logger.info("Project: %s", settings.jira_project)
    logger.info("Poll interval: %ds", args.interval)
    logger.info("Post results to Jira: %s", settings.jira_post_results)
    logger.info("=" * 60)

    await poll_loop(compiled_graph, interval_seconds=args.interval)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Poller stopped by user.")
        sys.exit(0)
