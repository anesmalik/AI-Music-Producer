/**
 * TypeScript types for the AI Music Producer Agent.
 *
 * These mirror the backend Pydantic models in schemas.py.
 * The backend sends these shapes as JSON in SSE events.
 */

// ── Enums as union types ──────────────────────────────────────────────────────

export type Mood =
  | "chill"
  | "energetic"
  | "dark"
  | "uplifting"
  | "melancholic"
  | "aggressive"
  | "dreamy"
  | "epic";

export type Stage =
  | "content_check"
  | "composing"
  | "reviewing"
  | "generating"
  | "complete"
  | "failed";

// ── Request & Response Models ─────────────────────────────────────────────────

/** What the user sends to POST /api/generate */
export interface MusicRequest {
  prompt: string;
  duration: number; // seconds, 15-300
  instrumental: boolean;
  mood: Mood | null;
  previous_brief: MusicBrief | null;
}

/** The Composer agent's structured output */
export interface MusicBrief {
  title: string;
  genre: string;
  bpm: number;
  key: string;
  instruments: string[];
  mood: string;
  mood_arc: string;
  structure: string[];
  duration: number;
  instrumental: boolean;
  lyrics: string | null;
  prompt_for_api: string;
}

/** The Reviewer agent's assessment */
export interface ReviewResult {
  score: number; // 0-100
  approved: boolean;
  issues: string[];
  suggestions: string[];
}

/** What comes back from ElevenLabs */
export interface GenerationResult {
  audio_url: string;
  duration: number;
  generation_id: string;
  meta: Record<string, unknown>;
}

/** Content guardrail result */
export interface ContentCheckResult {
  safe: boolean;
  reason: string | null;
}

// ── SSE Event Types ───────────────────────────────────────────────────────────

/** Base shape for every SSE event from the backend */
export interface SSEEventBase {
  stage: Stage;
  node: string;
  timestamp: string;
  message?: string;
  error?: string;
}

/** SSE event after content check passes */
export interface ContentCheckEvent extends SSEEventBase {
  content_check?: ContentCheckResult;
}

/** SSE event after Composer produces a brief */
export interface ComposeEvent extends SSEEventBase {
  brief?: MusicBrief;
  retry_count?: number;
}

/** SSE event after Reviewer scores the brief */
export interface ReviewEvent extends SSEEventBase {
  review?: ReviewResult;
}

/** SSE event after ElevenLabs generates audio */
export interface GenerateEvent extends SSEEventBase {
  results?: GenerationResult[];
}

/** Union of all possible SSE events */
export type SSEEvent =
  | ContentCheckEvent
  | ComposeEvent
  | ReviewEvent
  | GenerateEvent
  | SSEEventBase;

// ── UI State ──────────────────────────────────────────────────────────────────

/** The frontend's combined state for a generation run */
export interface GenerationState {
  status: "idle" | "running" | "complete" | "error";
  stage: Stage;
  brief: MusicBrief | null;
  review: ReviewResult | null;
  results: GenerationResult[];
  error: string | null;
  retryCount: number;
}

/** Default state for a new generation */
export const DEFAULT_GENERATION_STATE: GenerationState = {
  status: "idle",
  stage: "content_check",
  brief: null,
  review: null,
  results: [],
  error: null,
  retryCount: 0,
};
