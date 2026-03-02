"use client";

/**
 * AudioPlayer - Plays the generated music track.
 *
 * Uses the native HTML audio element with custom controls styled
 * to match the studio console aesthetic. Includes download button
 * and refine button for iteration.
 *
 * File location: frontend/src/components/audio-player.tsx
 */

import { useState, useRef, useEffect } from "react";
import { Button } from "@/components/ui/button";
import { GenerationResult, MusicBrief } from "@/lib/types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface AudioPlayerProps {
  result: GenerationResult | null;
  brief: MusicBrief | null;
  onRefine: () => void;
}

/** Format seconds to mm:ss */
function formatTime(seconds: number): string {
  if (isNaN(seconds)) return "0:00";
  const mins = Math.floor(seconds / 60);
  const secs = Math.floor(seconds % 60);
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

/**
 * Turn a brief title into a safe filename.
 * "Midnight Study Session" → "midnight-study-session.mp3"
 */
function toFilename(title: string): string {
  return (
    title
      .toLowerCase()
      .replace(/[^a-z0-9\s-]/g, "")
      .replace(/\s+/g, "-")
      .slice(0, 60) + ".mp3"
  );
}

export function AudioPlayer({ result, brief, onRefine }: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);

  // Reset player state when a new result comes in
  useEffect(() => {
    setIsPlaying(false);
    setCurrentTime(0);
    setDuration(0);
  }, [result]);

  if (!result) return null;

  // Build the audio URL
  const audioUrl = result.audio_url.startsWith("http")
    ? result.audio_url
    : `${API_BASE}/audio/${result.audio_url.split("/").pop()}`;

  // Build a nice filename for download
  const downloadFilename = brief ? toFilename(brief.title) : `track-${result.generation_id}.mp3`;

  const togglePlay = () => {
    const audio = audioRef.current;
    if (!audio) return;

    if (isPlaying) {
      audio.pause();
    } else {
      audio.play();
    }
    setIsPlaying(!isPlaying);
  };

  const handleTimeUpdate = () => {
    const audio = audioRef.current;
    if (!audio) return;
    setCurrentTime(audio.currentTime);
  };

  const handleLoadedMetadata = () => {
    const audio = audioRef.current;
    if (!audio) return;
    setDuration(audio.duration);
  };

  const handleEnded = () => {
    setIsPlaying(false);
    setCurrentTime(0);
  };

  const handleSeek = (e: React.MouseEvent<HTMLDivElement>) => {
    const audio = audioRef.current;
    if (!audio || !duration) return;

    const rect = e.currentTarget.getBoundingClientRect();
    const clickX = e.clientX - rect.left;
    const percentage = clickX / rect.width;
    audio.currentTime = percentage * duration;
  };

  const handleDownload = async () => {
    try {
      const response = await fetch(audioUrl);
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);

      const link = document.createElement("a");
      link.href = url;
      link.download = downloadFilename;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      URL.revokeObjectURL(url);
    } catch (error) {
      console.error("Download failed:", error);
    }
  };

  const progress = duration > 0 ? (currentTime / duration) * 100 : 0;

  return (
    <div className="space-y-4">
      {/* Hidden native audio element */}
      <audio
        ref={audioRef}
        src={audioUrl}
        onTimeUpdate={handleTimeUpdate}
        onLoadedMetadata={handleLoadedMetadata}
        onEnded={handleEnded}
        preload="metadata"
      />

      {/* Custom player UI */}
      <div className="bg-zinc-900/60 border border-zinc-800 rounded-lg p-4 space-y-3">
        {/* Play button + progress bar + time */}
        <div className="flex items-center gap-3">
          {/* Play/Pause button */}
          <button
            onClick={togglePlay}
            className="w-10 h-10 rounded-full bg-amber-500 hover:bg-amber-400 text-zinc-900 flex items-center justify-center transition-colors flex-shrink-0"
          >
            {isPlaying ? <PauseIcon /> : <PlayIcon />}
          </button>

          {/* Progress bar */}
          <div
            onClick={handleSeek}
            className="flex-1 h-2 bg-zinc-800 rounded-full cursor-pointer group relative"
          >
            <div
              className="h-full bg-amber-500/70 rounded-full transition-all duration-100 relative"
              style={{ width: `${progress}%` }}
            >
              <div className="absolute right-0 top-1/2 -translate-y-1/2 w-3 h-3 bg-amber-400 rounded-full opacity-0 group-hover:opacity-100 transition-opacity" />
            </div>
          </div>

          {/* Time display */}
          <span className="text-sm text-zinc-400 tabular-nums flex-shrink-0 w-[90px] text-right">
            {formatTime(currentTime)} / {formatTime(duration)}
          </span>
        </div>

        {/* Bottom row: generation info + actions */}
        <div className="flex items-center justify-between">
          <span className="text-xs text-zinc-600">
            ID: {result.generation_id}
          </span>
          <div className="flex items-center gap-2">
            <Button
              onClick={handleDownload}
              variant="outline"
              size="sm"
              className="border-zinc-700 text-zinc-400 hover:text-emerald-400 hover:border-emerald-500/30 text-xs"
            >
              ⬇ Download
            </Button>
            <Button
              onClick={onRefine}
              variant="outline"
              size="sm"
              className="border-zinc-700 text-zinc-400 hover:text-amber-400 hover:border-amber-500/30 text-xs"
            >
              🔄 Refine
            </Button>
          </div>
        </div>
      </div>
    </div>
  );
}

function PlayIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
      <path d="M4 2l10 6-10 6V2z" />
    </svg>
  );
}

function PauseIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 16 16" fill="currentColor">
      <rect x="3" y="2" width="4" height="12" />
      <rect x="9" y="2" width="4" height="12" />
    </svg>
  );
}
