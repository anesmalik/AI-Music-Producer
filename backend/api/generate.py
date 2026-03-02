"""
SSE Generation Endpoint.

POST /api/generate — accepts a MusicRequest, runs the LangGraph workflow,
and streams stage updates as Server-Sent Events (SSE).

## How SSE Works (for reference)

SSE is a one-way streaming protocol over HTTP. The server sends events
to the client as a continuous text stream. Each event looks like:

    event: stage_update
    data: {"stage": "composing", "data": {...}}

The client (frontend) connects with fetch() + ReadableStream and
receives events in real-time as the pipeline progresses.

Why SSE over WebSockets? SSE is simpler — it's just HTTP, works through
proxies/CDNs, auto-reconnects, and we only need server→client streaming.
WebSockets would be overkill since the client doesn't send data mid-stream.
"""

import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.models.schemas import MusicRequest, MusicState, Stage
from app.graph.workflow import build_music_graph, create_initial_state

logger = logging.getLogger(__name__)

router = APIRouter()

# Build the graph once at module level (it's reusable across requests)
music_graph = build_music_graph()


def format_sse_event(event_type: str, data: dict) -> str:
    """
    Format a dict as an SSE event string.

    SSE format:
        event: <event_type>
        data: <json_string>
        (blank line to terminate event)
    """
    json_data = json.dumps(data, default=str)
    return f"event: {event_type}\ndata: {json_data}\n\n"


async def stream_generation(request: MusicRequest):
    """
    Async generator that runs the LangGraph workflow and yields SSE events.

    Streams one event per node completion with the current stage and
    any relevant data (brief, review, results, errors).
    """
    initial_state = create_initial_state(request)

    # Send initial event
    yield format_sse_event("stage_update", {
        "stage": Stage.CONTENT_CHECK.value,
        "message": "Checking content safety...",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    try:
        # Stream the graph execution
        # astream() yields state updates after each node completes
        async for event in music_graph.astream(initial_state):
            # event is a dict with the node name as key and state update as value
            for node_name, state_update in event.items():
                stage = state_update.get("stage", "")
                error = state_update.get("error")

                # Build the SSE event data based on what the node produced
                event_data = {
                    "stage": stage,
                    "node": node_name,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }

                # Include relevant data based on which node just completed
                if node_name == "content_check":
                    content_check = state_update.get("content_check")
                    if content_check:
                        event_data["content_check"] = content_check.model_dump()
                    if error:
                        event_data["error"] = error
                        yield format_sse_event("error", event_data)
                        return

                    event_data["message"] = "Content approved, composing brief..."
                    yield format_sse_event("stage_update", event_data)

                elif node_name in ("compose", "compose_retry"):
                    brief = state_update.get("brief")
                    if brief:
                        event_data["brief"] = brief.model_dump()
                    event_data["message"] = "Brief composed, reviewing..."
                    event_data["retry_count"] = state_update.get("retry_count", 0)
                    yield format_sse_event("stage_update", event_data)

                elif node_name == "review":
                    review = state_update.get("review")
                    if review:
                        event_data["review"] = review.model_dump()
                        if review.approved:
                            event_data["message"] = (
                                f"Brief approved (score: {review.score}), "
                                f"generating music..."
                            )
                        else:
                            event_data["message"] = (
                                f"Brief needs revision (score: {review.score}), "
                                f"retrying..."
                            )
                    yield format_sse_event("stage_update", event_data)

                elif node_name == "generate":
                    if error:
                        event_data["error"] = error
                        yield format_sse_event("error", event_data)
                        return

                    results = state_update.get("results", [])
                    if results:
                        event_data["results"] = [r.model_dump() for r in results]
                    event_data["message"] = "Music generated!"
                    yield format_sse_event("stage_update", event_data)

                elif node_name == "present":
                    event_data["message"] = "Complete!"
                    yield format_sse_event("complete", event_data)

    except Exception as e:
        logger.error(f"Pipeline error: {e}", exc_info=True)
        yield format_sse_event("error", {
            "stage": Stage.FAILED.value,
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })


@router.post("/generate")
async def generate_music(request: MusicRequest):
    """
    Generate music from a text prompt.

    Accepts a MusicRequest and returns an SSE stream with real-time
    progress updates as the pipeline runs through:
    content_check → compose → review → generate → present

    SSE Events:
      - stage_update: Pipeline stage changed (includes stage data)
      - complete: Pipeline finished successfully (includes audio results)
      - error: Something went wrong (includes error message)
    """
    logger.info(f"Generation request: '{request.prompt[:80]}...'")

    return StreamingResponse(
        stream_generation(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # disable nginx buffering
        },
    )
