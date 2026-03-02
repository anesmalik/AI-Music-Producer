"use client";

/**
 * BriefCard - Displays the Composer's MusicBrief and Reviewer's score.
 *
 * This is the core value differentiator — it shows the user what
 * the AI "decided" about their track: genre, BPM, instruments, etc.
 * On ElevenLabs' site, this is a black box. Here it's visible.
 *
 * File location: frontend/src/components/brief-card.tsx
 */

import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { MusicBrief, ReviewResult } from "@/lib/types";

interface BriefCardProps {
  brief: MusicBrief | null;
  review: ReviewResult | null;
}

export function BriefCard({ brief, review }: BriefCardProps) {
  if (!brief) return null;

  return (
    <Card className="bg-zinc-900/60 border-zinc-800 overflow-hidden">
      {/* Header with title and review score */}
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg text-zinc-100">
            🎼 {brief.title}
          </CardTitle>
          {review && <ScoreBadge score={review.score} approved={review.approved} />}
        </div>
      </CardHeader>

      <CardContent className="space-y-4">
        {/* Primary details grid */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <DetailItem label="Genre" value={brief.genre} />
          <DetailItem label="BPM" value={String(brief.bpm)} />
          <DetailItem label="Key" value={brief.key} />
          <DetailItem
            label="Duration"
            value={`${Math.floor(brief.duration / 60)}:${(brief.duration % 60).toString().padStart(2, "0")}`}
          />
        </div>

        {/* Instruments */}
        <div className="space-y-1.5">
          <span className="text-xs text-zinc-500 uppercase tracking-wider">
            Instruments
          </span>
          <div className="flex flex-wrap gap-1.5">
            {brief.instruments.map((instrument) => (
              <Badge
                key={instrument}
                variant="outline"
                className="bg-zinc-800/50 border-zinc-700 text-zinc-300 text-xs font-normal"
              >
                {instrument}
              </Badge>
            ))}
          </div>
        </div>

        {/* Mood & structure row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
          <div className="space-y-1.5">
            <span className="text-xs text-zinc-500 uppercase tracking-wider">
              Mood
            </span>
            <p className="text-sm text-zinc-300">{brief.mood}</p>
          </div>
          <div className="space-y-1.5">
            <span className="text-xs text-zinc-500 uppercase tracking-wider">
              Mood Arc
            </span>
            <p className="text-sm text-zinc-300">{brief.mood_arc}</p>
          </div>
        </div>

        {/* Structure */}
        <div className="space-y-1.5">
          <span className="text-xs text-zinc-500 uppercase tracking-wider">
            Structure
          </span>
          <div className="flex items-center gap-1 flex-wrap">
            {brief.structure.map((section, index) => (
              <span key={index} className="flex items-center">
                <span className="text-sm text-zinc-300 bg-zinc-800/60 px-2 py-0.5 rounded">
                  {section}
                </span>
                {index < brief.structure.length - 1 && (
                  <span className="text-zinc-600 mx-1">→</span>
                )}
              </span>
            ))}
          </div>
        </div>

        {/* Lyrics (only if vocal) */}
        {!brief.instrumental && brief.lyrics && (
          <div className="space-y-1.5">
            <span className="text-xs text-zinc-500 uppercase tracking-wider">
              Lyrics
            </span>
            <p className="text-sm text-zinc-300 whitespace-pre-wrap bg-zinc-800/30 rounded-md p-3">
              {brief.lyrics}
            </p>
          </div>
        )}

        {/* Review feedback (if rejected) */}
        {review && !review.approved && (
          <div className="border-t border-zinc-800 pt-3 space-y-2">
            <span className="text-xs text-red-400/80 uppercase tracking-wider">
              Reviewer Feedback
            </span>
            {review.issues.length > 0 && (
              <div className="space-y-1">
                {review.issues.map((issue, i) => (
                  <p key={i} className="text-sm text-red-300/70">
                    • {issue}
                  </p>
                ))}
              </div>
            )}
            {review.suggestions.length > 0 && (
              <div className="space-y-1">
                {review.suggestions.map((suggestion, i) => (
                  <p key={i} className="text-sm text-amber-400/60">
                    💡 {suggestion}
                  </p>
                ))}
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}

/** Small labeled detail item used in the primary details grid */
function DetailItem({ label, value }: { label: string; value: string }) {
  return (
    <div className="space-y-1">
      <span className="text-xs text-zinc-500 uppercase tracking-wider">{label}</span>
      <p className="text-sm text-zinc-300 font-medium">{value}</p>
    </div>
  );
}

/** Score badge with color coding based on approval */
function ScoreBadge({ score, approved }: { score: number; approved: boolean }) {
  return (
    <Badge
      className={`
        text-sm font-semibold px-2.5
        ${approved
          ? "bg-emerald-500/15 text-emerald-400 border-emerald-500/30"
          : "bg-red-500/15 text-red-400 border-red-500/30"
        }
      `}
      variant="outline"
    >
      {approved ? "✓" : "✗"} {score}/100
    </Badge>
  );
}
