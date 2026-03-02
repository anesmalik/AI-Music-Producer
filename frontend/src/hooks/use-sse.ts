/**
 * useSSE - Custom hook for streaming SSE events from the backend.
 *
 * Connects to POST /api/generate, reads the SSE stream, and
 * updates GenerationState as events arrive.
 *
 * Now includes auth token support — the Clerk session token is
 * sent as a Bearer token in the Authorization header.
 *
 * Usage:
 *   const { getToken } = useAuth();
 *   const { state, generate, reset } = useSSE();
 *   const token = await getToken();
 *   generate({ prompt: "chill lo-fi beat", ... }, token);
 *
 * File location: frontend/src/hooks/use-sse.ts
 */

import { useState, useCallback, useRef } from "react";
import {
  MusicRequest,
  GenerationState,
  DEFAULT_GENERATION_STATE,
  SSEEvent,
  Stage,
} from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export function useSSE() {
  const [state, setState] = useState<GenerationState>(DEFAULT_GENERATION_STATE);

  // useRef to track if we should abort the stream
  const abortControllerRef = useRef<AbortController | null>(null);

  const generate = useCallback(
    async (request: MusicRequest, token?: string | null) => {
      // Cancel any existing stream
      if (abortControllerRef.current) {
        abortControllerRef.current.abort();
      }

      // Create new abort controller for this request
      const abortController = new AbortController();
      abortControllerRef.current = abortController;

      // Reset state for new generation
      setState({
        ...DEFAULT_GENERATION_STATE,
        status: "running",
      });

      try {
        // Build headers — include auth token if available
        const headers: Record<string, string> = {
          "Content-Type": "application/json",
        };
        if (token) {
          headers["Authorization"] = `Bearer ${token}`;
        }

        // Send the request — the response is an SSE stream
        const response = await fetch(`${API_BASE}/api/generate`, {
          method: "POST",
          headers,
          body: JSON.stringify(request),
          signal: abortController.signal,
        });

        if (!response.ok) {
          throw new Error(`Server error: ${response.status}`);
        }

        if (!response.body) {
          throw new Error("No response body — SSE streaming not supported");
        }

        // Read the SSE stream
        const reader = response.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          // Decode the chunk and add to buffer
          buffer += decoder.decode(value, { stream: true });

          // SSE events are separated by double newlines
          const events = buffer.split("\n\n");

          // Last element might be incomplete — keep it in the buffer
          buffer = events.pop() || "";

          for (const eventStr of events) {
            if (!eventStr.trim()) continue;

            // Parse the SSE event format:
            //   event: <type>
            //   data: <json>
            const lines = eventStr.split("\n");
            let eventType = "";
            let eventData = "";

            for (const line of lines) {
              if (line.startsWith("event: ")) {
                eventType = line.slice(7);
              } else if (line.startsWith("data: ")) {
                eventData = line.slice(6);
              }
            }

            if (!eventData) continue;

            try {
              const parsed: SSEEvent = JSON.parse(eventData);
              handleEvent(eventType, parsed, setState);
            } catch {
              console.warn("Failed to parse SSE event:", eventData);
            }
          }
        }
      } catch (error: unknown) {
        // Don't treat abort as an error
        if (error instanceof Error && error.name === "AbortError") return;

        const message =
          error instanceof Error ? error.message : "Unknown error occurred";

        setState((prev) => ({
          ...prev,
          status: "error",
          stage: "failed" as Stage,
          error: message,
        }));
      }
    },
    []
  );

  const reset = useCallback(() => {
    if (abortControllerRef.current) {
      abortControllerRef.current.abort();
    }
    setState(DEFAULT_GENERATION_STATE);
  }, []);

  return { state, generate, reset };
}

/**
 * Handle a single SSE event by updating the GenerationState.
 */
function handleEvent(
  eventType: string,
  event: SSEEvent,
  setState: React.Dispatch<React.SetStateAction<GenerationState>>
) {
  switch (eventType) {
    case "stage_update":
      setState((prev) => ({
        ...prev,
        stage: event.stage,
        brief: "brief" in event && event.brief ? event.brief : prev.brief,
        review:
          "review" in event && event.review ? event.review : prev.review,
        results:
          "results" in event && event.results
            ? event.results
            : prev.results,
        retryCount:
          "retry_count" in event && typeof event.retry_count === "number"
            ? event.retry_count
            : prev.retryCount,
      }));
      break;

    case "complete":
      setState((prev) => ({
        ...prev,
        status: "complete",
        stage: "complete",
      }));
      break;

    case "error":
      setState((prev) => ({
        ...prev,
        status: "error",
        stage: "failed",
        error: event.error || "An unknown error occurred",
      }));
      break;

    default:
      console.warn("Unknown SSE event type:", eventType);
  }
}
