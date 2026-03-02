"""
Data models for the AI Music Producer Agent pipeline.

These Pydantic models define the data contracts between every stage:
  MusicRequest → ContentCheckResult → MusicBrief → ReviewResult → GenerationResult

MusicState is the LangGraph TypedDict that carries all of the above through the graph.
"""

from __future__ import annotations

from enum import Enum
from typing import TypedDict

from pydantic import BaseModel, Field


# ── Enums ──────────────────────────────────────────────────────────────────────

class Mood(str, Enum):
    """Preset mood options for the UI mood selector."""
    CHILL = "chill"
    ENERGETIC = "energetic"
    DARK = "dark"
    UPLIFTING = "uplifting"
    MELANCHOLIC = "melancholic"
    AGGRESSIVE = "aggressive"
    DREAMY = "dreamy"
    EPIC = "epic"


class Stage(str, Enum):
    """Pipeline stages for SSE progress tracking."""
    CONTENT_CHECK = "content_check"
    COMPOSING = "composing"
    REVIEWING = "reviewing"
    GENERATING = "generating"
    COMPLETE = "complete"
    FAILED = "failed"


# ── 1. MusicRequest ────────────────────────────────────────────────────────────
# What the user sends in. The prompt is required; everything else has defaults.

class MusicRequest(BaseModel):
    prompt: str = Field(
        ...,
        min_length=1,
        max_length=1000,
        description="The user's music request, e.g. 'a chill lo-fi beat for studying'",
    )
    duration: int = Field(
        default=120,
        ge=15,   # minimum 15 seconds
        le=300,  # maximum 5 minutes
        description="Target duration in seconds (15s–5min)",
    )
    instrumental: bool = Field(
        default=True,
        description="True for instrumental, False for vocal",
    )
    mood: Mood | None = Field(
        default=None,
        description="Optional mood preset from the UI selector",
    )
    previous_brief: dict | None = Field(
        default=None,
        description="Previous MusicBrief as dict, sent by frontend for iteration",
    )


# ── 2. ContentCheckResult ──────────────────────────────────────────────────────
# Output from the LLM-based content guardrail, before the Composer sees anything.

class ContentCheckResult(BaseModel):
    safe: bool = Field(
        description="True if the request is appropriate for music generation",
    )
    reason: str | None = Field(
        default=None,
        description="Explanation if the request was rejected",
    )


# ── 3. MusicBrief ─────────────────────────────────────────────────────────────
# The Composer agent's structured output. This is the richest model — it
# captures everything needed to describe a track to the ElevenLabs API.

class MusicBrief(BaseModel):
    title: str = Field(
        description="Working title for the track",
    )
    genre: str = Field(
        description="Primary genre, e.g. 'lo-fi hip hop', 'ambient electronic'",
    )
    bpm: int = Field(
        ge=20,   # minimum 20 BPM
        le=300,  # maximum 300 BPM
        description="Tempo in beats per minute",
    )
    key: str = Field(
        description="Musical key, e.g. 'C minor', 'G major'",
    )
    instruments: list[str] = Field(
        min_length=1,
        description="List of instruments, e.g. ['Rhodes piano', 'vinyl crackle', 'soft drums']",
    )
    mood: str = Field(
        description="Overall mood description, e.g. 'relaxed and introspective'",
    )
    mood_arc: str = Field(
        description="How the mood evolves, e.g. 'starts mellow, builds slightly, fades out'",
    )
    structure: list[str] = Field(
        min_length=1,
        description="Song sections, e.g. ['intro', 'verse', 'chorus', 'outro']",
    )
    duration: int = Field(
        ge=15,   # minimum 15 seconds
        le=300,  # maximum 5 minutes
        description="Target duration in seconds",
    )
    instrumental: bool = Field(
        description="True for instrumental, False for vocal",
    )
    lyrics: str | None = Field(
        default=None,
        description="Lyrics text, only when instrumental=False",
    )
    prompt_for_api: str = Field(
        description="Final condensed prompt string sent to ElevenLabs API",
    )


# ── 4. ReviewResult ───────────────────────────────────────────────────────────
# The Reviewer agent's assessment of a MusicBrief.

class ReviewResult(BaseModel):
    score: int = Field(
        ge=0,    # minimum 0
        le=100,  # maximum 100
        description="Confidence score (0-100) for the brief's quality",
    )
    approved: bool = Field(
        description="True if score >= 70 and brief is ready for generation",
    )
    issues: list[str] = Field(
        default_factory=list,
        description="Problems found, e.g. ['BPM too low for death metal']",
    )
    suggestions: list[str] = Field(
        default_factory=list,
        description="How to fix issues, e.g. ['Increase BPM to 150-200']",
    )


# ── 5. GenerationResult ───────────────────────────────────────────────────────
# What comes back from ElevenLabs after successful audio generation.

class GenerationResult(BaseModel):
    audio_url: str = Field(
        description="URL to the generated audio file",
    )
    duration: float = Field(
        description="Actual audio duration in seconds",
    )
    generation_id: str = Field(
        description="ElevenLabs generation ID for reference",
    )
    meta: dict = Field(
        default_factory=dict,
        description="Additional metadata from the API response",
    )


# ── 6. MusicState ─────────────────────────────────────────────────────────────
# The LangGraph StateGraph state. This TypedDict is what flows between nodes.
# Each node reads what it needs and writes its output back.

class MusicState(TypedDict, total=False):
    # Core pipeline data
    request: MusicRequest
    content_check: ContentCheckResult | None
    brief: MusicBrief | None
    review: ReviewResult | None
    results: list[GenerationResult]

    # Pipeline control
    stage: str
    retry_count: int
    error: str | None

    # Iteration support (previous generation context)
    previous_brief: MusicBrief | None
    previous_results: list[GenerationResult]
