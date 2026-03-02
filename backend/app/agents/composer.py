"""
Composer Agent.

Takes a vague user request and produces a structured MusicBrief.
Acts as a music producer who interprets the user's intent and fills in
all the production details: genre, BPM, key, instruments, mood, structure, etc.

Uses LangChain's with_structured_output() to guarantee the response
conforms to the MusicBrief Pydantic model.
"""

import logging

from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import get_settings
from app.models.schemas import MusicBrief, MusicRequest

logger = logging.getLogger(__name__)

COMPOSER_SYSTEM_PROMPT = """\
You are an expert music producer and composer. Your job is to take a user's music request \
and create a detailed, structured music production brief.

## Your Responsibilities
- Interpret vague requests into specific musical parameters
- Choose appropriate genre, BPM, key, instruments, and mood based on the request
- Design a coherent song structure (intro, verse, chorus, bridge, outro, etc.)
- Write a clear, detailed prompt for an AI music generation API
- If the user wants vocals (instrumental=False), write fitting lyrics

## Musical Knowledge Guidelines
- BPM ranges: ballad (60-80), chill/lo-fi (70-90), pop (100-130), rock (110-140), \
dance/EDM (120-150), drum & bass (160-180)
- Always pick a key that fits the mood: minor keys for darker/melancholic feels, \
major keys for brighter/uplifting moods
- Choose instruments that are authentic to the genre
- Structure should match the duration: shorter tracks (under 60s) need fewer sections, \
longer tracks (2-3 min) should have full verse-chorus structure

## The prompt_for_api Field
This is the MOST IMPORTANT field. It is the actual text prompt sent to the music generation API. \
Write it as a clear, detailed natural language description that combines all the brief's \
parameters into one cohesive instruction. Include genre, mood, tempo, instruments, \
structure, and any vocal/lyric direction. Keep it under 500 characters.

## Rules
- Always fill in EVERY field — never leave anything vague
- BPM must be a specific number, not a range
- Instruments list must have at least 2 items
- Structure must have at least 2 sections
- Duration comes from the user's request — respect it
- If the user provides no mood preference, infer the best mood from context
"""

ITERATION_CONTEXT_TEMPLATE = """\

## Previous Generation Context
The user previously generated a track with this brief:
- Title: {title}
- Genre: {genre}
- BPM: {bpm}
- Key: {key}
- Instruments: {instruments}
- Mood: {mood}
- Structure: {structure}

The user now wants a modification. Preserve what works from the previous brief \
and adjust based on their new request. Treat this as a refinement, not a fresh start.
"""


def build_composer_chain(model_name: str = "gpt-4o-mini", temperature: float = 0.7):
    """
    Build the Composer chain: LLM with structured output bound to MusicBrief.

    Args:
        model_name: OpenAI model to use.
        temperature: Controls creativity. 0.7 gives good variety while staying coherent.

    Returns:
        A LangChain runnable that takes messages and returns a MusicBrief.
    """
    settings = get_settings()
    llm = ChatOpenAI(model=model_name, temperature=temperature, api_key=settings.openai_api_key)

    # with_structured_output forces the LLM to return a valid MusicBrief
    # Under the hood, this uses function calling — the LLM MUST conform to the schema
    composer = llm.with_structured_output(MusicBrief)

    return composer


def compose_brief(
    request: MusicRequest,
    previous_brief: dict | None = None,
    model_name: str = "gpt-4o-mini",
) -> MusicBrief:
    """
    Synchronous: Generate a MusicBrief from a user request.

    Args:
        request: The user's music request (prompt, duration, instrumental, mood).
        previous_brief: Optional dict of a previous MusicBrief for iteration context.
        model_name: OpenAI model to use.

    Returns:
        A fully populated MusicBrief.
    """
    composer = build_composer_chain(model_name=model_name)
    messages = _build_messages(request, previous_brief)

    logger.info(f"Composing brief for: '{request.prompt}'")
    brief = composer.invoke(messages)
    logger.info(f"Brief composed: '{brief.title}' ({brief.genre}, {brief.bpm} BPM)")

    return brief


async def compose_brief_async(
    request: MusicRequest,
    previous_brief: dict | None = None,
    model_name: str = "gpt-4o-mini",
) -> MusicBrief:
    """
    Async version: Generate a MusicBrief from a user request.

    Same as compose_brief() but uses ainvoke() for async FastAPI endpoints.
    """
    composer = build_composer_chain(model_name=model_name)
    messages = _build_messages(request, previous_brief)

    logger.info(f"Composing brief for: '{request.prompt}'")
    brief = await composer.ainvoke(messages)
    logger.info(f"Brief composed: '{brief.title}' ({brief.genre}, {brief.bpm} BPM)")

    return brief


def _build_messages(
    request: MusicRequest,
    previous_brief: dict | None = None,
) -> list:
    """
    Build the message list for the Composer LLM.

    Constructs:
      1. System message with the Composer's role and guidelines
      2. (Optional) Iteration context from previous brief
      3. Human message with the user's request and parameters
    """
    # Start with the base system prompt
    system_content = COMPOSER_SYSTEM_PROMPT

    # If iterating on a previous brief, append context to the system prompt
    if previous_brief:
        instruments_str = ", ".join(previous_brief.get("instruments", []))
        structure_str = " → ".join(previous_brief.get("structure", []))

        system_content += ITERATION_CONTEXT_TEMPLATE.format(
            title=previous_brief.get("title", "Unknown"),
            genre=previous_brief.get("genre", "Unknown"),
            bpm=previous_brief.get("bpm", "Unknown"),
            key=previous_brief.get("key", "Unknown"),
            instruments=instruments_str,
            mood=previous_brief.get("mood", "Unknown"),
            structure=structure_str,
        )

    # Build the human message with the user's request and parameters
    human_content = f"Music request: {request.prompt}\n"
    human_content += f"Duration: {request.duration} seconds\n"
    human_content += f"Instrumental: {request.instrumental}\n"

    if request.mood:
        human_content += f"Mood preference: {request.mood.value}\n"

    messages = [
        SystemMessage(content=system_content),
        HumanMessage(content=human_content),
    ]

    return messages
