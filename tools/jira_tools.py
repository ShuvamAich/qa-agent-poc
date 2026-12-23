"""Jira integration tools — via MCP Jira server (mcp.jira.tools.sap).

Routes all Jira operations through the MCP server instead of calling the
Jira REST API directly. This avoids the per-user rate limiting on
jira.tools.sap.

The MCP server is connected via SSE transport using the `mcp` Python SDK.
"""

import json
import logging
from pathlib import Path
from typing import Optional

import httpx
from mcp.client.streamable_http import streamable_http_client
from mcp import ClientSession

from config import MCP_JIRA_URL, MCP_JIRA_AUTH_TOKEN, JIRA_PROJECT, JIRA_TEST_ISSUETYPE

logger = logging.getLogger(__name__)

# Cache directory — if a JSON file exists for an issue, use it instead of MCP.
CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"

# Cache discovered tool names on first connection
_discovered_tools: list[str] = []


# ── MCP transport layer ──────────────────────────────────────────────────


async def _call_mcp(tool_name: str, arguments: dict) -> dict:
    """Call a single tool on the Jira MCP server via SSE and return parsed JSON.

    Opens a fresh SSE connection per call. Acceptable for a PoC that
    processes one story at a time (~4 calls per run).
    """
    headers = {}
    if MCP_JIRA_AUTH_TOKEN:
        headers["Authorization"] = f"Bearer {MCP_JIRA_AUTH_TOKEN}"

    logger.debug("MCP → %s(%s)", tool_name, json.dumps(arguments, default=str)[:200])

    async with httpx.AsyncClient(headers=headers, timeout=httpx.Timeout(30.0, read=120.0)) as http_client:
        async with streamable_http_client(url=MCP_JIRA_URL, http_client=http_client) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                # Discover available tools on first call (helps debugging)
                global _discovered_tools
                if not _discovered_tools:
                    tools_resp = await session.list_tools()
                    _discovered_tools = [t.name for t in tools_resp.tools]
                    logger.info("MCP Jira: %d tools available: %s", len(_discovered_tools), _discovered_tools[:10])

                result = await session.call_tool(tool_name, arguments)

                # Parse the first text content block as JSON
                if result.content:
                    for item in result.content:
                        if hasattr(item, "text") and item.text:
                            try:
                                parsed = json.loads(item.text)
                                logger.debug("MCP ← %s: %d chars JSON", tool_name, len(item.text))
                                return parsed
                            except json.JSONDecodeError:
                                logger.debug("MCP ← %s: plain text (%d chars)", tool_name, len(item.text))
                                return {"raw_text": item.text}

                logger.warning("MCP ← %s: empty response", tool_name)
                return {}


def _safe_get(obj, *keys, default=""):
    """Safely traverse nested dicts/objects — returns default if any key is missing."""
    current = obj
    for key in keys:
        if isinstance(current, dict):
            current = current.get(key, None)
        else:
            current = None
        if current is None:
            return default
    return current


# ── Public API — same signatures the agents import ───────────────────────


async def fetch_issue(issue_key: str) -> dict:
    """Fetch a Jira issue — tries local cache first, then MCP.

    Returns the same shape as the old REST-based version so agents
    don't need changes.
    """
    # --- Cache fallback: read from cache/<ISSUE_KEY>.json if it exists ---
    cache_file = CACHE_DIR / f"{issue_key}.json"
    if cache_file.exists():
        logger.info("fetch_issue: using cached data from %s", cache_file)
        return json.loads(cache_file.read_text())

    # --- Live: call MCP ---
    raw = await _call_mcp("jira_get_issue", {
        "issue_key": issue_key,
        "fields": "summary,description,status,priority,labels,components,issuetype,assignee,reporter",
    })

    # The MCP response structure may vary — handle both flat and nested
    fields = raw.get("fields", raw)

    # Normalise nested objects (status, priority, etc. can be dicts or strings)
    def _name(val):
        if isinstance(val, dict):
            return val.get("name", val.get("displayName", str(val)))
        return str(val) if val else ""

    def _names_list(val):
        if isinstance(val, list):
            return [_name(v) if isinstance(v, dict) else str(v) for v in val]
        return []

    return {
        "key": raw.get("key", issue_key),
        "summary": _safe_get(fields, "summary") or "",
        "description": _safe_get(fields, "description") or "",
        "issue_type": _name(fields.get("issuetype")),
        "status": _name(fields.get("status")),
        "priority": _name(fields.get("priority")),
        "labels": _names_list(fields.get("labels", [])),
        "components": _names_list(fields.get("components", [])),
        "linked_issues": [],  # Links require a separate MCP call; skip for now
        "reporter": _name(fields.get("reporter")),
        "assignee": _name(fields.get("assignee")),
    }


async def search_issues(jql: str, max_results: int = 10) -> list[dict]:
    """Run a JQL query via MCP and return a list of issue summaries."""
    raw = await _call_mcp("jira_search", {
        "jql": jql,
        "limit": max_results,
        "fields": "summary,status,issuetype",
    })

    # Response is typically {"issues": [...], "total": N}
    issues = raw.get("issues", [])
    if not isinstance(issues, list):
        logger.warning("search_issues: unexpected response shape: %s", type(issues))
        return []

    results = []
    for issue in issues:
        fields = issue.get("fields", issue)
        results.append({
            "key": issue.get("key", ""),
            "summary": _safe_get(fields, "summary") or "",
            "status": _safe_get(fields, "status", "name") or "",
            "issue_type": _safe_get(fields, "issuetype", "name") or "",
        })
    return results


async def add_comment(issue_key: str, body: str) -> bool:
    """Add a comment to a Jira issue via MCP."""
    try:
        await _call_mcp("jira_add_comment", {
            "issue_key": issue_key,
            "body": body,
        })
        logger.info("Added comment to %s via MCP (%d chars)", issue_key, len(body))
        return True
    except Exception as e:
        logger.warning("Could not add comment to %s via MCP: %s", issue_key, e)
        return False


async def update_issue_labels(
    issue_key: str,
    add_labels: Optional[list[str]] = None,
    remove_labels: Optional[list[str]] = None,
) -> bool:
    """Add or remove labels on a Jira issue via MCP."""
    try:
        # Fetch current labels first
        issue = await fetch_issue(issue_key)
        current = set(issue.get("labels", []))

        if add_labels:
            current.update(add_labels)
        if remove_labels:
            current -= set(remove_labels)

        await _call_mcp("jira_update_issue", {
            "issue_key": issue_key,
            "fields": json.dumps({"labels": list(current)}),
        })
        logger.info("Updated labels on %s via MCP: %s", issue_key, current)
        return True
    except Exception as e:
        logger.warning("Could not update labels on %s via MCP: %s", issue_key, e)
        return False


async def create_test_case(
    summary: str,
    description: str,
    linked_story_key: str,
    priority: str = "Medium",
    labels: Optional[list[str]] = None,
) -> str:
    """Create a test case issue in Jira via MCP and link it to the source story."""
    additional = {"priority": {"name": priority}}
    if labels:
        additional["labels"] = labels

    result = await _call_mcp("jira_create_issue", {
        "project_key": JIRA_PROJECT,
        "summary": summary,
        "description": description,
        "issue_type": JIRA_TEST_ISSUETYPE,
        "additional_fields": json.dumps(additional),
    })

    new_key = result.get("key", "")
    if new_key:
        logger.info("Created test case %s for story %s via MCP", new_key, linked_story_key)
        # Link to source story
        try:
            await _call_mcp("jira_create_issue_link", {
                "link_type": "Relates",
                "inward_issue_key": new_key,
                "outward_issue_key": linked_story_key,
            })
        except Exception as e:
            logger.warning("Could not link %s → %s: %s", new_key, linked_story_key, e)
    else:
        logger.warning("create_test_case: no key in MCP response: %s", result)

    return new_key
