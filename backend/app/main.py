"""
FastAPI Application.

Main entry point for the AI Music Producer Agent backend.

Registers:
  - CORS middleware (for Next.js frontend)
  - SSE generation endpoint (POST /api/generate)
  - Static file serving for generated audio
  - Health check endpoint
"""

import os
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.generate import router as generate_router
from app.services.elevenlabs import AUDIO_OUTPUT_DIR
from app.services.cleanup import cleanup_loop
from app.middleware.auth import ClerkAuthMiddleware

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

# Load CORS origins from environment or use default
# Handles both formats: "http://localhost:3000" and '["http://localhost:3000"]'
raw_origins = os.getenv("CORS_ORIGINS", "http://localhost:3000")
# Strip brackets and quotes if present (from .env JSON-style format)
cors_origins = [
    origin.strip().strip('"').strip("'")
    for origin in raw_origins.strip("[]").split(",")
    if origin.strip()
]

# Create the FastAPI app
app = FastAPI(
    title="AI Music Producer Agent",
    description="Multi-agent music production pipeline with real-time SSE streaming",
    version="1.0.0",
)

# CORS middleware — allows the Next.js frontend to make requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routes
app.include_router(generate_router, prefix="/api")

# Clerk auth middleware — validates JWT tokens on protected routes
# Must be added AFTER CORS middleware so preflight requests aren't blocked
app.add_middleware(ClerkAuthMiddleware)

# Serve generated audio files as static files
# Frontend accesses audio at: GET /audio/<filename>.mp3
AUDIO_OUTPUT_DIR.mkdir(exist_ok=True)
app.mount("/audio", StaticFiles(directory=str(AUDIO_OUTPUT_DIR)), name="audio")


@app.get("/health")
async def health_check():
    """Health check endpoint for monitoring and container orchestration."""
    return {
        "status": "healthy",
        "service": "music-producer-agent",
    }


@app.on_event("startup")
async def start_cleanup_task():
    """Start the background audio file cleanup task."""
    import asyncio
    asyncio.create_task(cleanup_loop())


@app.get("/")
async def root():
    """Root endpoint with API info."""
    return {
        "service": "AI Music Producer Agent",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "generate": "POST /api/generate (SSE stream)",
            "audio": "GET /audio/<filename>.mp3",
            "health": "GET /health",
        },
    }
