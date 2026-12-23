"""
LLM helper — provides an async `call_llm()` function used by all agents.

Wraps ChatAnthropic (Claude via SAP Hyperspace proxy's Anthropic endpoint)
with a simple system-prompt + user-message interface.
"""

import logging
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage

from config import (
    HYPERSPACE_BASE_URL,
    HYPERSPACE_API_KEY,
    LLM_MODEL,
    LLM_MODEL_STRONG,
    LLM_TEMPERATURE,
    LLM_MAX_TOKENS,
)

logger = logging.getLogger(__name__)

# The Hyperspace proxy routes Anthropic models via /anthropic/v1/messages.
# Strip any /openai/v1 suffix and use /anthropic instead.
_ANTHROPIC_BASE = HYPERSPACE_BASE_URL.replace("/openai/v1", "").replace("/v1", "").rstrip("/") + "/anthropic"


def _build_client(temperature: float = None, strong: bool = False, max_tokens: int = None) -> ChatAnthropic:
    """Return a ChatAnthropic instance routed through the Hyperspace proxy."""
    if not HYPERSPACE_BASE_URL:
        raise EnvironmentError(
            "HYPERSPACE_BASE_URL is not set. "
            "Copy .env.example → .env and fill in your Hyperspace proxy URL."
        )
    return ChatAnthropic(
        base_url=_ANTHROPIC_BASE,
        api_key=HYPERSPACE_API_KEY,
        model_name=LLM_MODEL_STRONG if strong else LLM_MODEL,
        temperature=temperature if temperature is not None else LLM_TEMPERATURE,
        max_tokens=max_tokens if max_tokens is not None else LLM_MAX_TOKENS,
    )


async def call_llm(
    system_prompt: str,
    user_message: str,
    temperature: float = None,
    strong: bool = False,
    max_tokens: int = None,
) -> str:
    """
    Call the LLM with a system prompt and user message.

    Args:
        system_prompt: The system-level instructions.
        user_message: The user-level content (requirements, code context, etc.).
        temperature: Override the default temperature.
        strong: If True, use the stronger model variant.

    Returns:
        The LLM's text response.
    """
    client = _build_client(temperature=temperature, strong=strong, max_tokens=max_tokens)

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_message),
    ]

    logger.debug("call_llm: %d chars system, %d chars user", len(system_prompt), len(user_message))
    response = await client.ainvoke(messages)
    text = response.content

    logger.debug("call_llm: response %d chars", len(text))
    return text
