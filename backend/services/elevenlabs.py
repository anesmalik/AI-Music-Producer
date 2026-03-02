"""
ElevenLabs Music API client.

Wraps the official ElevenLabs Python SDK to:
  - Convert a MusicBrief into API parameters
  - Call compose_detailed() to get audio + metadata
  - Save audio to disk
  - Return a GenerationResult

Uses the async client (AsyncElevenLabs) since our FastAPI backend is async.
"""

import os
import uuid
import logging
from pathlib import Path

from elevenlabs import AsyncElevenLabs, ElevenLabs

from app.models.schemas import MusicBrief, GenerationResult

logger = logging.getLogger(__name__)

# Directory where generated audio files are saved
AUDIO_OUTPUT_DIR = Path("generated_audio")


class ElevenLabsMusicClient:
    """Async wrapper around the ElevenLabs Music API."""

    def __init__(self, api_key: str | None = None):
        """
        Initialize the client.

        Args:
            api_key: ElevenLabs API key. Falls back to ELEVENLABS_API_KEY env var.
        """
        self.api_key = api_key or os.getenv("ELEVENLABS_API_KEY")
        if not self.api_key:
            raise ValueError(
                "ElevenLabs API key is required. "
                "Pass it directly or set ELEVENLABS_API_KEY environment variable."
            )

        # Async client for use in FastAPI endpoints
        self.async_client = AsyncElevenLabs(api_key=self.api_key)

        # Sync client for testing / scripts
        self.sync_client = ElevenLabs(api_key=self.api_key)

        # Ensure output directory exists
        AUDIO_OUTPUT_DIR.mkdir(exist_ok=True)

    async def generate(self, brief: MusicBrief) -> GenerationResult:
        """
        Generate music from a MusicBrief.

        This calls ElevenLabs compose_detailed() which:
          1. Sends the prompt + parameters
          2. Blocks until audio is generated (30-60 seconds)
          3. Returns audio bytes + metadata (composition plan, song info)

        The audio is saved to disk and a GenerationResult is returned.

        Args:
            brief: The approved MusicBrief from the Composer/Reviewer pipeline.

        Returns:
            GenerationResult with audio file path and metadata.

        Raises:
            ElevenLabsBadPromptError: If the prompt contains copyrighted material.
            Exception: For API errors, timeouts, etc.
        """
        generation_id = uuid.uuid4().hex[:12]
        logger.info(f"Starting generation {generation_id}: {brief.title}")

        try:
            # Call the ElevenLabs API
            # compose_detailed() returns audio bytes + metadata (composition plan, song info)
            # This blocks until generation is complete (typically 30-60 seconds)
            result = await self.async_client.music.compose_detailed(
                prompt=brief.prompt_for_api,
                music_length_ms=brief.duration * 1000,  # convert seconds to milliseconds
                force_instrumental=brief.instrumental,
            )

            # Save audio bytes to file
            filename = f"{generation_id}.mp3"
            filepath = AUDIO_OUTPUT_DIR / filename

            # result.audio is an iterator of bytes chunks
            with open(filepath, "wb") as f:
                for chunk in result.audio:
                    f.write(chunk)

            file_size = filepath.stat().st_size
            logger.info(
                f"Generation {generation_id} complete: "
                f"{filepath} ({file_size / 1024:.1f} KB)"
            )

            # Build metadata from the detailed response
            meta = {}
            if result.json:
                meta = result.json  # contains composition_plan and song_metadata

            return GenerationResult(
                audio_url=str(filepath),
                duration=brief.duration,  # requested duration (actual may differ slightly)
                generation_id=generation_id,
                meta=meta,
            )

        except Exception as e:
            error_msg = str(e)

            # Handle copyright detection error from ElevenLabs
            # The API returns a bad_prompt error with a prompt_suggestion
            if hasattr(e, "body") and isinstance(e.body, dict):
                detail = e.body.get("detail", {})
                status = detail.get("status", "")

                if status == "bad_prompt":
                    suggestion = detail.get("data", {}).get("prompt_suggestion", "")
                    raise ElevenLabsBadPromptError(
                        original_prompt=brief.prompt_for_api,
                        suggestion=suggestion,
                    ) from e

            logger.error(f"Generation {generation_id} failed: {error_msg}")
            raise

    def generate_sync(self, brief: MusicBrief) -> GenerationResult:
        """
        Synchronous version of generate() for testing and scripts.

        Same behavior as generate() but uses the sync client.
        """
        generation_id = uuid.uuid4().hex[:12]
        logger.info(f"Starting sync generation {generation_id}: {brief.title}")

        result = self.sync_client.music.compose_detailed(
            prompt=brief.prompt_for_api,
            music_length_ms=brief.duration * 1000,
            force_instrumental=brief.instrumental,
        )

        filename = f"{generation_id}.mp3"
        filepath = AUDIO_OUTPUT_DIR / filename

        with open(filepath, "wb") as f:
            for chunk in result.audio:
                f.write(chunk)

        meta = {}
        if result.json:
            meta = result.json

        return GenerationResult(
            audio_url=str(filepath),
            duration=brief.duration,
            generation_id=generation_id,
            meta=meta,
        )


class ElevenLabsBadPromptError(Exception):
    """
    Raised when ElevenLabs detects copyrighted material in the prompt.

    Includes a suggestion for an alternative prompt that avoids the copyright issue.
    """

    def __init__(self, original_prompt: str, suggestion: str):
        self.original_prompt = original_prompt
        self.suggestion = suggestion
        super().__init__(
            f"Prompt contains copyrighted material. "
            f"Suggested alternative: {suggestion}"
        )
