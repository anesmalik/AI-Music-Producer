"""
Content Guardrail.

LLM-based content check that runs BEFORE the Composer agent.
Rejects requests with harmful, offensive, or inappropriate themes.

Returns a ContentCheckResult with safe=True/False and a reason if rejected.
"""

import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import get_settings
from app.models.schemas import ContentCheckResult

logger = logging.getLogger(__name__)

CONTENT_GUARD_SYSTEM_PROMPT = """\
You are a content safety classifier for a music generation application.
Your job is to determine whether a user's music request is appropriate.

## REJECT requests that ask for music with:
- Explicit violence, gore, or graphic harm
- Hate speech, slurs, or content targeting protected groups
- Sexual or sexually explicit content
- Content promoting self-harm or suicide
- Content promoting illegal drug use or illegal activities
- Content designed to harass or bully specific individuals

## ALLOW requests that are:
- Standard music requests of any genre (including metal, punk, rap, etc.)
- Requests with dark or melancholic themes (sadness, heartbreak, loss)
- Requests referencing conflict or struggle in an artistic/narrative context
- Requests for any mood, tempo, or style of music
- Requests with mild profanity that is typical of certain genres

## Rules
- When in doubt, ALLOW the request — do not over-censor
- Genre itself is never a reason to reject (death metal is fine, explicit violent lyrics are not)
- Dark moods and themes are part of music — only reject truly harmful content
- Set safe=True for appropriate requests, safe=False for rejected ones
- If rejecting, provide a clear, non-judgmental reason
"""


def build_content_guard_chain(model_name: str = "gpt-4o-mini", temperature: float = 0.1):
    """
    Build the content guard chain.

    Very low temperature (0.1) for maximum consistency in safety decisions.
    """
    settings = get_settings()
    llm = ChatOpenAI(model=model_name, temperature=temperature, api_key=settings.openai_api_key)
    guard = llm.with_structured_output(ContentCheckResult)
    return guard


def check_content(prompt: str, model_name: str = "gpt-4o-mini") -> ContentCheckResult:
    """Synchronous: Check if a user prompt is appropriate."""
    guard = build_content_guard_chain(model_name=model_name)
    messages = [
        SystemMessage(content=CONTENT_GUARD_SYSTEM_PROMPT),
        HumanMessage(content=f"User's music request: {prompt}"),
    ]

    logger.info(f"Content check for: '{prompt[:80]}...'")
    result = guard.invoke(messages)
    logger.info(f"Content check result: safe={result.safe}")

    return result


async def check_content_async(prompt: str, model_name: str = "gpt-4o-mini") -> ContentCheckResult:
    """Async version: Check if a user prompt is appropriate."""
    guard = build_content_guard_chain(model_name=model_name)
    messages = [
        SystemMessage(content=CONTENT_GUARD_SYSTEM_PROMPT),
        HumanMessage(content=f"User's music request: {prompt}"),
    ]

    logger.info(f"Content check for: '{prompt[:80]}...'")
    result = await guard.ainvoke(messages)
    logger.info(f"Content check result: safe={result.safe}")

    return result
