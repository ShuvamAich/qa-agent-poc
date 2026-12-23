"""Centralised configuration — loads all settings from environment variables."""

import os
from dotenv import load_dotenv

load_dotenv()

# ---------------------------------------------------------------------------
# LLM — Claude via SAP Hyperspace Proxy
# The proxy exposes an OpenAI-compatible API (/v1/chat/completions).
# Daily budget: €10/day. At ~€0.20/story, that's ~50 stories/day.
# ---------------------------------------------------------------------------
HYPERSPACE_BASE_URL: str = os.getenv("HYPERSPACE_BASE_URL", "")
HYPERSPACE_API_KEY: str = os.getenv("HYPERSPACE_API_KEY", "")
LLM_MODEL: str = os.getenv("LLM_MODEL", "claude-sonnet-4-6")
LLM_MODEL_STRONG: str = os.getenv("LLM_MODEL_STRONG", "claude-sonnet-4-6")
LLM_TEMPERATURE: float = float(os.getenv("LLM_TEMPERATURE", "0.2"))
LLM_MAX_TOKENS: int = int(os.getenv("LLM_MAX_TOKENS", "4096"))

# ---------------------------------------------------------------------------
# Jira (Server / Data Center)
# ---------------------------------------------------------------------------
JIRA_SERVER: str = os.getenv("JIRA_SERVER", "https://jira.tools.sap")
JIRA_USER: str = os.getenv("JIRA_USER", "")
JIRA_API_TOKEN: str = os.getenv("JIRA_API_TOKEN", "")
JIRA_PROJECT: str = os.getenv("JIRA_PROJECT", "ECP")
JIRA_TRIGGER_ISSUETYPE: str = os.getenv("JIRA_TRIGGER_ISSUETYPE", "Development")
JIRA_TEST_ISSUETYPE: str = os.getenv("JIRA_TEST_ISSUETYPE", "Bug")  # confirm with team

# ---------------------------------------------------------------------------
# GitHub
# ---------------------------------------------------------------------------
GITHUB_TOKEN: str = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPO: str = os.getenv("GITHUB_REPO", "")  # e.g. "SAP/your-repo-name"

# ---------------------------------------------------------------------------
# Memory (ChromaDB + nomic-embed-text)
# ---------------------------------------------------------------------------
CHROMA_PERSIST_DIR: str = os.getenv("CHROMA_PERSIST_DIR", "./chromadb_store")
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "nomic-ai/nomic-embed-text-v1.5")

# ---------------------------------------------------------------------------
# MCP Jira Server (replaces direct REST API — avoids rate limiting)
# The MCP server at mcp.jira.tools.sap proxies Jira requests.
# ---------------------------------------------------------------------------
MCP_JIRA_URL: str = os.getenv("MCP_JIRA_URL", "https://mcp.jira.tools.sap/mcp")
MCP_JIRA_AUTH_TOKEN: str = os.getenv("MCP_JIRA_AUTH_TOKEN", JIRA_API_TOKEN)

# ---------------------------------------------------------------------------
# Polling trigger
# ---------------------------------------------------------------------------
POLL_INTERVAL_SECONDS: int = int(os.getenv("POLL_INTERVAL_SECONDS", "60"))

# Default JQL: current user's stories in the active sprint.
# Override via POLL_JQL in .env for custom scoping.
POLL_JQL: str = os.getenv(
    "POLL_JQL",
    f'project = {JIRA_PROJECT} AND assignee = currentUser() AND sprint in openSprints()',
)

# Whether to actually post generated test cases back to Jira
# Set to False during development to avoid spamming issues.
JIRA_POST_RESULTS: bool = os.getenv("JIRA_POST_RESULTS", "true").lower() == "true"

# GitHub default branch
GITHUB_DEFAULT_BRANCH: str = os.getenv("GITHUB_DEFAULT_BRANCH", "main")


# ---------------------------------------------------------------------------
# Settings namespace — agents import `from config import settings` for
# attribute-style access.  Tools continue to use the module-level constants.
# ---------------------------------------------------------------------------
class _Settings:
    """Thin wrapper that exposes config constants as attributes."""

    @property
    def jira_project(self) -> str:
        return JIRA_PROJECT

    @property
    def jira_post_results(self) -> bool:
        return JIRA_POST_RESULTS

    @property
    def github_repo(self) -> str:
        return GITHUB_REPO

    @property
    def github_default_branch(self) -> str:
        return GITHUB_DEFAULT_BRANCH

    @property
    def jira_server(self) -> str:
        return JIRA_SERVER


settings = _Settings()
