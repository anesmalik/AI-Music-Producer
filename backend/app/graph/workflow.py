"""
LangGraph Workflow Orchestration.

Wires the Content Guard, Composer, Reviewer, and Generator into a
StateGraph with conditional routing and stage tracking.

Graph flow:
  START → content_check → compose → review → [conditional]
    ├── approved → generate → present → END
    ├── not approved + retries left → compose (loop back)
    └── not approved + max retries reached → END (error)

Each node updates the MusicState and sets the current stage
for SSE progress events.
"""

import logging

from langgraph.graph import StateGraph, START, END

from app.models.schemas import (
    MusicState,
    MusicRequest,
    Stage,
)
from app.agents.content_guard import check_content_async
from app.agents.composer import compose_brief_async
from app.agents.reviewer import review_brief_async
from app.services.elevenlabs import ElevenLabsMusicClient, ElevenLabsBadPromptError

logger = logging.getLogger(__name__)

# Maximum times the Composer can retry after Reviewer rejection
MAX_RETRIES = 2


# ── Node Functions ─────────────────────────────────────────────────────────────
# Each node takes MusicState, does its work, and returns a partial state update.
# LangGraph merges the returned dict into the existing state.


async def content_check_node(state: MusicState) -> dict:
    """
    Node 1: Content guardrail.

    Checks the user's prompt for harmful/offensive content.
    If rejected, sets error and stage=FAILED so the graph stops.
    """
    logger.info("=== Node: content_check ===")
    request: MusicRequest = state["request"]

    result = await check_content_async(request.prompt)

    if not result.safe:
        logger.warning(f"Content rejected: {result.reason}")
        return {
            "content_check": result,
            "stage": Stage.FAILED.value,
            "error": f"Content rejected: {result.reason}",
        }

    return {
        "content_check": result,
        "stage": Stage.COMPOSING.value,
    }


async def compose_node(state: MusicState) -> dict:
    """
    Node 2: Composer agent.

    Takes the user's request (and optional previous_brief for iteration)
    and produces a structured MusicBrief.

    On retry (after Reviewer rejection), the Composer gets the review
    feedback through the request prompt to improve the brief.
    """
    logger.info("=== Node: compose ===")
    request: MusicRequest = state["request"]
    retry_count = state.get("retry_count", 0)

    # On retry, append reviewer feedback to help the Composer improve
    if retry_count > 0 and state.get("review"):
        review = state["review"]
        feedback_prompt = (
            f"{request.prompt}\n\n"
            f"[REVIEWER FEEDBACK - Please address these issues]\n"
            f"Issues: {'; '.join(review.issues)}\n"
            f"Suggestions: {'; '.join(review.suggestions)}"
        )
        # Create a modified request with feedback appended
        modified_request = MusicRequest(
            prompt=feedback_prompt,
            duration=request.duration,
            instrumental=request.instrumental,
            mood=request.mood,
            previous_brief=request.previous_brief,
        )
    else:
        modified_request = request

    brief = await compose_brief_async(
        request=modified_request,
        previous_brief=request.previous_brief,
    )

    return {
        "brief": brief,
        "stage": Stage.REVIEWING.value,
    }


async def review_node(state: MusicState) -> dict:
    """
    Node 3: Reviewer agent.

    Evaluates the MusicBrief for quality, coherence, and API compatibility.
    Returns a ReviewResult with score, approval, and feedback.
    """
    logger.info("=== Node: review ===")
    brief = state["brief"]

    result = await review_brief_async(brief)

    return {
        "review": result,
    }


async def generate_node(state: MusicState) -> dict:
    """
    Node 4: ElevenLabs generator.

    Sends the approved MusicBrief to ElevenLabs and returns audio.
    This is the expensive step — only reached after Reviewer approval.
    """
    logger.info("=== Node: generate ===")
    brief = state["brief"]

    try:
        client = ElevenLabsMusicClient()
        result = await client.generate(brief)

        return {
            "results": [result],
            "stage": Stage.GENERATING.value,
        }

    except ElevenLabsBadPromptError as e:
        logger.warning(f"ElevenLabs copyright issue: {e.suggestion}")
        return {
            "results": [],
            "stage": Stage.FAILED.value,
            "error": (
                f"ElevenLabs rejected the prompt due to copyright. "
                f"Suggested alternative: {e.suggestion}"
            ),
        }

    except Exception as e:
        logger.error(f"Generation failed: {e}")
        return {
            "results": [],
            "stage": Stage.FAILED.value,
            "error": f"Music generation failed: {str(e)}",
        }


async def present_node(state: MusicState) -> dict:
    """
    Node 5: Presenter.

    Packages the final results. In a stateful system, this is where
    you'd save to history. For now it just marks the pipeline as complete
    and copies the current brief/results to previous_* for iteration.
    """
    logger.info("=== Node: present ===")

    return {
        "stage": Stage.COMPLETE.value,
        "previous_brief": state.get("brief"),
        "previous_results": state.get("results", []),
    }


# ── Routing Functions ──────────────────────────────────────────────────────────


def after_content_check(state: MusicState) -> str:
    """Route after content check: continue if safe, end if rejected."""
    if state.get("stage") == Stage.FAILED.value:
        return END
    return "compose"


def after_review(state: MusicState) -> str:
    """
    Route after review:
      - approved → generate
      - not approved + retries left → compose (retry)
      - not approved + max retries → END with error
    """
    review = state.get("review")

    if review and review.approved:
        logger.info(f"Brief approved (score={review.score}), proceeding to generation")
        return "generate"

    retry_count = state.get("retry_count", 0)

    if retry_count < MAX_RETRIES:
        logger.info(
            f"Brief rejected (score={review.score if review else 'N/A'}), "
            f"retry {retry_count + 1}/{MAX_RETRIES}"
        )
        return "compose_retry"

    logger.warning(f"Brief rejected after {MAX_RETRIES} retries, giving up")
    return "fail"


async def fail_node(state: MusicState) -> dict:
    """
    Terminal error node for retry exhaustion.

    Routing functions cannot update state, so when after_review runs out
    of retries it routes here instead of directly to END. This node sets
    the error message before the graph terminates.
    """
    review = state.get("review")
    score = review.score if review else "N/A"
    return {
        "stage": Stage.FAILED.value,
        "error": (
            f"Brief could not be approved after {MAX_RETRIES} retries "
            f"(last score: {score}). "
            f"Try rephrasing your request."
        ),
    }


async def compose_retry_node(state: MusicState) -> dict:
    """
    Increment retry count, then re-run the Composer.

    This is a separate node (not the same as compose_node) so that
    LangGraph can track the retry as a distinct step in the graph.
    """
    new_retry_count = state.get("retry_count", 0) + 1
    logger.info(f"Compose retry #{new_retry_count}")

    # Re-run the composer (it will pick up review feedback from state)
    compose_result = await compose_node({**state, "retry_count": new_retry_count})

    return {
        **compose_result,
        "retry_count": new_retry_count,
    }


# ── Graph Builder ──────────────────────────────────────────────────────────────


def build_music_graph() -> StateGraph:
    """
    Build and compile the music production LangGraph.

    Returns a compiled graph ready to be invoked or streamed.

    Graph structure:
      START → content_check →(conditional)→ compose → review →(conditional)
        ├── generate → present → END
        └── compose_retry → review (loop)
    """
    graph = StateGraph(MusicState)

    # Add nodes
    graph.add_node("guard", content_check_node)
    graph.add_node("compose", compose_node)
    graph.add_node("reviewer", review_node)
    graph.add_node("compose_retry", compose_retry_node)
    graph.add_node("generate", generate_node)
    graph.add_node("present", present_node)
    graph.add_node("fail", fail_node)

    # Add edges
    # START → guard
    graph.add_edge(START, "guard")

    # guard → compose (if safe) or END (if rejected)
    graph.add_conditional_edges("guard", after_content_check)

    # compose → reviewer
    graph.add_edge("compose", "reviewer")

    # reviewer → generate (if approved) or compose_retry (if rejected) or fail (max retries)
    graph.add_conditional_edges("reviewer", after_review)

    # compose_retry → reviewer (loop back)
    graph.add_edge("compose_retry", "reviewer")

    # generate → present
    graph.add_edge("generate", "present")

    # present → END
    graph.add_edge("present", END)

    # fail → END (retry exhaustion error path)
    graph.add_edge("fail", END)

    compiled = graph.compile()
    logger.info("Music production graph compiled successfully")

    return compiled


def create_initial_state(request: MusicRequest) -> MusicState:
    """
    Create the initial MusicState for a new graph run.

    Sets up the state with the user's request and default values.
    """
    return MusicState(
        request=request,
        content_check=None,
        brief=None,
        review=None,
        results=[],
        stage=Stage.CONTENT_CHECK.value,
        retry_count=0,
        error=None,
        previous_brief=None,
        previous_results=[],
    )
