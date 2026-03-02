"""
Reviewer Agent.

Validates a MusicBrief for quality, musical coherence, and API compatibility
before committing to an expensive ElevenLabs generation call.

Returns a ReviewResult with a confidence score (0-100), approval status,
and actionable feedback if the brief needs improvement.

Uses with_structured_output(ReviewResult) to guarantee typed output.
"""

import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import get_settings
from app.models.schemas import MusicBrief, ReviewResult

logger = logging.getLogger(__name__)

REVIEWER_SYSTEM_PROMPT = """\
You are a senior music production quality reviewer. Your job is to evaluate a music \
production brief BEFORE it is sent to an AI music generation API.

## Your Review Criteria

### 1. Musical Coherence (most important)
- Does the BPM match the genre? (e.g., lo-fi should be 70-90, not 160)
- Does the key fit the mood? (minor keys for dark/melancholic, major for uplifting)
- Are the instruments authentic to the genre? (e.g., no heavy distorted guitars in ambient)
- Does the mood_arc make sense for the structure and duration?

### 2. Prompt Quality
- Is prompt_for_api clear, specific, and under 500 characters?
- Does it capture the essence of all the brief's parameters?
- Would a music generation AI understand this prompt unambiguously?

### 3. Structure & Duration Fit
- Does the number of sections make sense for the duration?
  - Under 30s: 1-2 sections
  - 30-60s: 2-3 sections
  - 60-120s: 3-5 sections
  - 120-300s: 4-8 sections
- Are the section names standard and logical in order?

### 4. Completeness
- Are all fields filled with specific values (no vague placeholders)?
- If instrumental=False, are there lyrics provided?
- If instrumental=True, lyrics should be null

### 5. API Compatibility
- Duration must be between 15 and 300 seconds
- BPM must be between 20 and 300
- Instruments list must not be empty

## Scoring Guide
- 90-100: Excellent brief, ready for generation
- 70-89: Good brief with minor issues, still approved
- 50-69: Significant issues, needs revision
- Below 50: Major problems, needs substantial rework

## Rules
- Set approved=True ONLY if score >= 70
- Set approved=False if score < 70
- For every issue you find, provide a specific, actionable suggestion to fix it
- Be constructive — the Composer agent will use your feedback to improve the brief
- Focus on issues that would actually affect generation quality
- Do NOT nitpick — minor style preferences are not issues
"""


def build_reviewer_chain(model_name: str = "gpt-4o-mini", temperature: float = 0.3):
    """
    Build the Reviewer chain: LLM with structured output bound to ReviewResult.

    Args:
        model_name: OpenAI model to use.
        temperature: Low temperature (0.3) for consistent, analytical reviews.

    Returns:
        A LangChain runnable that takes messages and returns a ReviewResult.
    """
    settings = get_settings()
    llm = ChatOpenAI(model=model_name, temperature=temperature, api_key=settings.openai_api_key)

    # with_structured_output forces the LLM to return a valid ReviewResult
    reviewer = llm.with_structured_output(ReviewResult)

    return reviewer


def review_brief(
    brief: MusicBrief,
    model_name: str = "gpt-4o-mini",
) -> ReviewResult:
    """
    Synchronous: Review a MusicBrief and return a ReviewResult.

    Args:
        brief: The MusicBrief to review.
        model_name: OpenAI model to use.

    Returns:
        A ReviewResult with score, approved status, issues, and suggestions.
    """
    reviewer = build_reviewer_chain(model_name=model_name)
    messages = _build_messages(brief)

    logger.info(f"Reviewing brief: '{brief.title}'")
    result = reviewer.invoke(messages)
    logger.info(
        f"Review complete: score={result.score}, approved={result.approved}, "
        f"issues={len(result.issues)}"
    )

    return result


async def review_brief_async(
    brief: MusicBrief,
    model_name: str = "gpt-4o-mini",
) -> ReviewResult:
    """
    Async version: Review a MusicBrief and return a ReviewResult.

    Same as review_brief() but uses ainvoke() for async FastAPI endpoints.
    """
    reviewer = build_reviewer_chain(model_name=model_name)
    messages = _build_messages(brief)

    logger.info(f"Reviewing brief: '{brief.title}'")
    result = await reviewer.ainvoke(messages)
    logger.info(
        f"Review complete: score={result.score}, approved={result.approved}, "
        f"issues={len(result.issues)}"
    )

    return result


def _build_messages(brief: MusicBrief) -> list:
    """
    Build the message list for the Reviewer LLM.

    The brief is formatted as readable text so the LLM can evaluate each field.
    """
    instruments_str = ", ".join(brief.instruments)
    structure_str = " → ".join(brief.structure)

    brief_text = f"""## Music Brief to Review

**Title:** {brief.title}
**Genre:** {brief.genre}
**BPM:** {brief.bpm}
**Key:** {brief.key}
**Instruments:** {instruments_str}
**Mood:** {brief.mood}
**Mood Arc:** {brief.mood_arc}
**Structure:** {structure_str}
**Duration:** {brief.duration} seconds
**Instrumental:** {brief.instrumental}
**Lyrics:** {brief.lyrics or "None (instrumental)"}

**Prompt for API:** {brief.prompt_for_api}"""

    messages = [
        SystemMessage(content=REVIEWER_SYSTEM_PROMPT),
        HumanMessage(content=brief_text),
    ]

    return messages
