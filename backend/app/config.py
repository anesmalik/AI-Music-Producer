"""
Environment configuration.

Loads API keys and settings from environment variables.
Uses pydantic-settings for validation — the app won't start
if required keys are missing.
"""

from pathlib import Path
from pydantic_settings import BaseSettings

# Absolute path to the .env file, regardless of working directory
_ENV_FILE = Path(__file__).parent.parent / ".env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # API Keys (required)
    openai_api_key: str
    elevenlabs_api_key: str

    # Clerk Auth (required for production, optional for local dev)
    clerk_secret_key: str = ""
    clerk_publishable_key: str = ""

    # Server settings
    host: str = "0.0.0.0"
    port: int = 8000
    cors_origins: list[str] = ["http://localhost:3000"]  # Next.js dev server

    # LLM settings
    llm_model: str = "gpt-4o-mini"

    # Rate limiting
    max_generations_per_hour: int = 5

    class Config:
        env_file = str(_ENV_FILE)
        env_file_encoding = "utf-8"


def get_settings() -> Settings:
    """Load and return application settings."""
    return Settings()
