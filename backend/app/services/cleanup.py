"""
Audio File Cleanup Service.

Background task that periodically deletes generated audio files
older than 24 hours. Runs as an asyncio task started on FastAPI startup.

File location: backend/app/services/cleanup.py
"""

import asyncio
import logging
import time
from pathlib import Path

from app.services.elevenlabs import AUDIO_OUTPUT_DIR

logger = logging.getLogger(__name__)

# Files older than this (in seconds) get deleted
MAX_AGE_SECONDS = 24 * 60 * 60  # 24 hours

# How often to check for old files (in seconds)
CHECK_INTERVAL_SECONDS = 60 * 60  # every hour


def cleanup_old_files(directory: Path = AUDIO_OUTPUT_DIR, max_age: int = MAX_AGE_SECONDS) -> int:
    """
    Delete files older than max_age seconds from the directory.

    Returns the number of files deleted.
    """
    if not directory.exists():
        return 0

    now = time.time()
    deleted = 0

    for filepath in directory.glob("*.mp3"):
        try:
            file_age = now - filepath.stat().st_mtime
            if file_age > max_age:
                filepath.unlink()
                deleted += 1
                logger.info(f"Deleted old audio file: {filepath.name} (age: {file_age / 3600:.1f}h)")
        except Exception as e:
            logger.error(f"Failed to delete {filepath.name}: {e}")

    return deleted


async def cleanup_loop():
    """
    Async loop that runs cleanup_old_files periodically.

    Started as a background task on FastAPI startup.
    """
    logger.info(
        f"Audio cleanup task started "
        f"(max age: {MAX_AGE_SECONDS // 3600}h, "
        f"check interval: {CHECK_INTERVAL_SECONDS // 60}min)"
    )

    while True:
        try:
            deleted = cleanup_old_files()
            if deleted > 0:
                logger.info(f"Cleanup: deleted {deleted} old audio file(s)")
        except Exception as e:
            logger.error(f"Cleanup error: {e}")

        await asyncio.sleep(CHECK_INTERVAL_SECONDS)
