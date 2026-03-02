"use client";

/**
 * StageProgress - Horizontal stepper showing pipeline stages.
 *
 * Displays: Check → Compose → Review → Generate → Complete
 * Each stage lights up as the backend SSE events progress.
 *
 * File location: frontend/src/components/stage-progress.tsx
 */

import { Stage } from "@/lib/types";

interface StageProgressProps {
  currentStage: Stage;
  retryCount: number;
}

// Pipeline stages in order, with display labels
const STAGES: { key: Stage; label: string; icon: string }[] = [
  { key: "content_check", label: "Check", icon: "🛡️" },
  { key: "composing", label: "Compose", icon: "✍️" },
  { key: "reviewing", label: "Review", icon: "🔍" },
  { key: "generating", label: "Generate", icon: "🎵" },
  { key: "complete", label: "Complete", icon: "✅" },
];

// Map each stage to its index for comparison
const STAGE_ORDER: Record<string, number> = {
  content_check: 0,
  composing: 1,
  reviewing: 2,
  generating: 3,
  complete: 4,
  failed: -1,
};

export function StageProgress({ currentStage, retryCount }: StageProgressProps) {
  const currentIndex = STAGE_ORDER[currentStage] ?? -1;
  const isFailed = currentStage === "failed";

  return (
    <div className="space-y-3">
      {/* Stage stepper */}
      <div className="flex items-center justify-between">
        {STAGES.map((stage, index) => {
          const isComplete = currentIndex > index;
          const isActive = currentIndex === index;
          const isPending = currentIndex < index;

          return (
            <div key={stage.key} className="flex items-center flex-1 last:flex-none">
              {/* Stage circle + label */}
              <div className="flex flex-col items-center gap-1.5">
                <div
                  className={`
                    w-9 h-9 rounded-full flex items-center justify-center text-sm
                    transition-all duration-500
                    ${isComplete
                      ? "bg-amber-500/20 text-amber-400 ring-1 ring-amber-500/40"
                      : isActive
                        ? "bg-amber-500/30 text-amber-300 ring-2 ring-amber-500 animate-pulse"
                        : isFailed
                          ? "bg-red-500/10 text-zinc-600 ring-1 ring-zinc-800"
                          : "bg-zinc-900/50 text-zinc-600 ring-1 ring-zinc-800"
                    }
                  `}
                >
                  {stage.icon}
                </div>
                <span
                  className={`
                    text-xs font-medium transition-colors duration-500
                    ${isComplete
                      ? "text-amber-400/70"
                      : isActive
                        ? "text-amber-300"
                        : "text-zinc-600"
                    }
                  `}
                >
                  {stage.label}
                </span>
              </div>

              {/* Connector line between stages */}
              {index < STAGES.length - 1 && (
                <div className="flex-1 mx-2 mb-6">
                  <div
                    className={`
                      h-[2px] transition-all duration-700
                      ${isComplete
                        ? "bg-amber-500/40"
                        : "bg-zinc-800"
                      }
                    `}
                  />
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Retry indicator */}
      {retryCount > 0 && currentStage === "composing" && (
        <p className="text-xs text-amber-500/60 text-center">
          Retry {retryCount}/2 — Composer is addressing reviewer feedback
        </p>
      )}

      {/* Failed indicator */}
      {isFailed && (
        <p className="text-xs text-red-400/80 text-center">
          Pipeline stopped due to an error
        </p>
      )}
    </div>
  );
}
