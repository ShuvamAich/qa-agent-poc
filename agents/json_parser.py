"""Robust JSON extraction from LLM responses.

Handles:
- Markdown code fences (```json ... ```)
- Unclosed/truncated code fences
- Truncated JSON (recovers complete objects)
"""

import json
import logging
import re

logger = logging.getLogger(__name__)

CLOSE_SUFFIXES = [
    "",       # already valid
    "}",      # missing outer brace
    "]}",     # missing array bracket + outer brace
]


def extract_json(response: str | None) -> dict | None:
    """Extract a JSON dict from an LLM response string.

    Returns the parsed dict, or None if extraction fails.
    """
    if not response:
        return None

    # 1. Strip markdown code fences (closed or unclosed)
    cleaned = response.strip()
    cleaned = re.sub(r"^```json?\s*", "", cleaned)
    cleaned = re.sub(r"```\s*$", "", cleaned.strip())

    # 2. Try parsing directly
    try:
        result = json.loads(cleaned)
        if isinstance(result, dict):
            return result
    except (json.JSONDecodeError, TypeError):
        pass

    # 3. Response was likely truncated — try closing open brackets
    last_brace = cleaned.rfind("}")
    if last_brace > 0:
        truncated = cleaned[:last_brace + 1]
        for suffix in CLOSE_SUFFIXES:
            try:
                result = json.loads(truncated + suffix)
                if isinstance(result, dict):
                    logger.info(
                        "extract_json: recovered truncated JSON (suffix=%r)",
                        suffix,
                    )
                    return result
            except json.JSONDecodeError:
                continue

    # 4. Even more aggressive: find the top-level { and work from there
    first_brace = cleaned.find("{")
    if first_brace > 0:
        return extract_json(cleaned[first_brace:])

    return None
