"""GitHub integration tools — search code and read files.

Uses PyGithub against the SAP GitHub Enterprise instance.
"""

import logging
from typing import Optional
from github import Github, Auth

from config import GITHUB_TOKEN, GITHUB_REPO

logger = logging.getLogger(__name__)

_client: Optional[Github] = None
_repo = None


def _get_repo():
    """Lazy singleton for the GitHub repo handle."""
    global _client, _repo
    if _repo is None:
        if not GITHUB_TOKEN or not GITHUB_REPO:
            raise EnvironmentError(
                "GITHUB_TOKEN and GITHUB_REPO must be set in .env"
            )
        _client = Github(
            base_url="https://github.tools.sap/api/v3",
            auth=Auth.Token(GITHUB_TOKEN),
        )
        _repo = _client.get_repo(GITHUB_REPO)
        logger.info("Connected to GitHub repo %s", GITHUB_REPO)
    return _repo


def search_code(query: str, repo: str = None, max_results: int = 5) -> list[dict]:
    """Search for code in the repo matching the query string.

    Returns a list of dicts with keys: path, name, score, url.
    """
    try:
        repo = _get_repo()
        # GitHub code search within the repo
        full_query = f"{query} repo:{GITHUB_REPO}"
        results = _client.search_code(full_query)

        items = []
        for i, result in enumerate(results):
            if i >= max_results:
                break
            items.append({
                "path": result.path,
                "name": result.name,
                "url": result.html_url,
            })
        logger.info("Code search for '%s' returned %d results", query, len(items))
        return items
    except Exception as e:
        logger.warning("GitHub code search failed: %s", e)
        return []


def get_file_content(file_path: str, ref: str = "main") -> str:
    """Read a file from the repo and return its decoded text content.

    Args:
        file_path: Path within the repo (e.g. 'src/api/routes.py').
        ref: Branch or commit ref. Defaults to 'main'.

    Returns:
        The file content as a string, truncated to 10 000 chars to stay
        within LLM context limits.
    """
    try:
        repo = _get_repo()
        content = repo.get_contents(file_path, ref=ref)

        if isinstance(content, list):
            # It's a directory — return the listing
            return "\n".join(f"  {c.path}" for c in content)

        decoded = content.decoded_content.decode("utf-8", errors="replace")
        # Truncate to avoid blowing up LLM context
        max_chars = 10_000
        if len(decoded) > max_chars:
            decoded = decoded[:max_chars] + f"\n\n... [truncated at {max_chars} chars]"

        logger.info("Read %s (%d chars)", file_path, len(decoded))
        return decoded
    except Exception as e:
        logger.warning("Could not read %s: %s", file_path, e)
        return f"Error reading {file_path}: {e}"


def get_repo_tree(path: str = "", ref: str = "main") -> list[str]:
    """List files and directories at a given path in the repo.

    Returns a list of paths (files and dirs) one level deep.
    """
    try:
        repo = _get_repo()
        contents = repo.get_contents(path, ref=ref)
        if not isinstance(contents, list):
            contents = [contents]
        return [c.path for c in contents]
    except Exception as e:
        logger.warning("Could not list repo tree at '%s': %s", path, e)
        return []


# ── Async wrappers (agents await these) ──────────────────────────────────

import asyncio  # noqa: E402

_search_code_sync = search_code
_get_file_content_sync = get_file_content


async def search_code(query: str, repo: str = None, max_results: int = 5) -> list[dict]:  # noqa: F811
    """Async wrapper around the sync search_code."""
    return await asyncio.to_thread(_search_code_sync, query, repo, max_results)


async def get_file_content(  # noqa: F811
    path: str = None, file_path: str = None, ref: str = "main", repo: str = None,
) -> str:
    """Async wrapper around the sync get_file_content."""
    resolved_path = path or file_path
    return await asyncio.to_thread(_get_file_content_sync, resolved_path, ref)
