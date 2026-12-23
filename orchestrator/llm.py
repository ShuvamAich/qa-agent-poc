"""LLM factory — returns a Claude instance via the SAP Hyperspace proxy.

The proxy exposes an OpenAI-compatible API, so we use ChatOpenAI with a
custom base_url. If the proxy uses Anthropic's native /v1/messages format
instead, swap to ChatAnthropic (see the commented alternative below).

Budget: €10/day via the proxy. At ~€0.20/story, ~50 stories/day.
"""

from langchain_openai import ChatOpenAI

from config import (
    HYPERSPACE_BASE_URL,
    HYPERSPACE_API_KEY,
    LLM_MODEL,
    LLM_MODEL_STRONG,
    LLM_TEMPERATURE,
    LLM_MAX_TOKENS,
)


def get_llm(strong: bool = False) -> ChatOpenAI:
    """Return a Claude LLM instance routed through the Hyperspace proxy.

    Args:
        strong: If True, use the stronger model (for test case generation).
                Both default to claude-sonnet-4-20250514 unless overridden in .env.
    """
    if not HYPERSPACE_BASE_URL:
        raise EnvironmentError(
            "HYPERSPACE_BASE_URL is not set. "
            "Copy .env.example → .env and fill in your Hyperspace proxy URL."
        )

    return ChatOpenAI(
        base_url=HYPERSPACE_BASE_URL,
        api_key=HYPERSPACE_API_KEY,
        model=LLM_MODEL_STRONG if strong else LLM_MODEL,
        temperature=LLM_TEMPERATURE,
        max_tokens=LLM_MAX_TOKENS,
    )


# ── Alternative: direct Anthropic SDK ────────────────────────────────────
# If the Hyperspace proxy is NOT OpenAI-compatible (i.e. it uses
# Anthropic's native /v1/messages format), uncomment and use this instead.
#
# from langchain_anthropic import ChatAnthropic
#
# def get_llm(strong: bool = False) -> ChatAnthropic:
#     return ChatAnthropic(
#         base_url=HYPERSPACE_BASE_URL,
#         api_key=HYPERSPACE_API_KEY,
#         model=LLM_MODEL_STRONG if strong else LLM_MODEL,
#         temperature=LLM_TEMPERATURE,
#         max_tokens=LLM_MAX_TOKENS,
#     )
