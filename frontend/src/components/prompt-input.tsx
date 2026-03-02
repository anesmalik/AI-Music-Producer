"use client";

/**
 * PromptInput - The main input section for music generation.
 *
 * Contains: text area with example prompts, duration slider,
 * instrumental toggle, mood selector, and the Generate button.
 *
 * File location: frontend/src/components/prompt-input.tsx
 */

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Slider } from "@/components/ui/slider";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { MusicRequest, Mood, MusicBrief } from "@/lib/types";

interface PromptInputProps {
  onGenerate: (request: MusicRequest) => void;
  isRunning: boolean;
  previousBrief: MusicBrief | null;
}

// Example prompts users can click to fill the input
const EXAMPLE_PROMPTS = [
  { text: "Chill lo-fi beat for late night studying", icon: "🌙" },
  { text: "Epic orchestral battle theme with heavy drums", icon: "⚔️" },
  { text: "Smooth jazz for a rainy afternoon cafe", icon: "☕" },
  { text: "Arabic Oud melody with dark atmospheric vibes", icon: "🪕" },
  { text: "Upbeat synthwave for a neon-lit city drive", icon: "🌆" },
  { text: "Acoustic folk song about wandering the mountains", icon: "🏔️" },
];

// Mood options for the dropdown
const MOOD_OPTIONS: { value: Mood; label: string }[] = [
  { value: "chill", label: "🌙 Chill" },
  { value: "energetic", label: "⚡ Energetic" },
  { value: "dark", label: "🌑 Dark" },
  { value: "uplifting", label: "☀️ Uplifting" },
  { value: "melancholic", label: "🌧️ Melancholic" },
  { value: "aggressive", label: "🔥 Aggressive" },
  { value: "dreamy", label: "☁️ Dreamy" },
  { value: "epic", label: "🏔️ Epic" },
];

// Format seconds into a readable string
function formatDuration(seconds: number): string {
  const mins = Math.floor(seconds / 60);
  const secs = seconds % 60;
  return `${mins}:${secs.toString().padStart(2, "0")}`;
}

export function PromptInput({
  onGenerate,
  isRunning,
  previousBrief,
}: PromptInputProps) {
  const [prompt, setPrompt] = useState("");
  const [duration, setDuration] = useState(120);
  const [instrumental, setInstrumental] = useState(true);
  const [mood, setMood] = useState<Mood | null>(null);

  const isEmpty = prompt.trim() === "";

  const handleSubmit = () => {
    if (isEmpty || isRunning) return;

    const request: MusicRequest = {
      prompt: prompt.trim(),
      duration,
      instrumental,
      mood,
      previous_brief: previousBrief,
    };

    onGenerate(request);
  };

  // Handle Enter key (Shift+Enter for newline, Enter to submit)
  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  // Pre-fill prompt for iteration
  const handleRefine = () => {
    if (previousBrief) {
      setPrompt(`Like my last track "${previousBrief.title}" but `);
    }
  };

  // Fill input with an example prompt
  const handleExampleClick = (text: string) => {
    setPrompt(text);
  };

  return (
    <div className="space-y-5">
      {/* Text area */}
      <div className="space-y-2">
        <Textarea
          placeholder='Describe your track... e.g. "a chill lo-fi beat for studying"'
          value={prompt}
          onChange={(e) => setPrompt(e.target.value)}
          onKeyDown={handleKeyDown}
          disabled={isRunning}
          className="min-h-[100px] resize-none bg-zinc-900/50 border-zinc-700 text-zinc-100 placeholder:text-zinc-500 focus:border-amber-500/50 focus:ring-amber-500/20"
        />
        {previousBrief && (
          <button
            onClick={handleRefine}
            className="text-sm text-amber-500/70 hover:text-amber-500 transition-colors"
          >
            🔄 Refine from: &ldquo;{previousBrief.title}&rdquo;
          </button>
        )}
      </div>

      {/* Example prompts — only show when input is empty and not running */}
      {isEmpty && !isRunning && !previousBrief && (
        <div className="space-y-2.5">
          <span className="text-xs text-zinc-500 uppercase tracking-wider">
            Try one of these
          </span>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {EXAMPLE_PROMPTS.map((example) => (
              <button
                key={example.text}
                onClick={() => handleExampleClick(example.text)}
                className="text-left px-3 py-2.5 rounded-lg border border-zinc-800 bg-zinc-900/30 hover:bg-zinc-800/50 hover:border-zinc-700 text-sm text-zinc-400 hover:text-zinc-200 transition-all group"
              >
                <span className="mr-2 opacity-60 group-hover:opacity-100 transition-opacity">
                  {example.icon}
                </span>
                {example.text}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Controls row */}
      <div className="flex flex-wrap items-end gap-5">
        {/* Duration slider */}
        <div className="flex-1 min-w-[200px] space-y-2">
          <label className="text-sm text-zinc-400">
            Duration:{" "}
            <span className="text-zinc-200 font-medium">
              {formatDuration(duration)}
            </span>
          </label>
          <Slider
            value={[duration]}
            onValueChange={(val) => setDuration(val[0])}
            min={15}
            max={300}
            step={15}
            disabled={isRunning}
            className="[&_[role=slider]]:bg-amber-500 [&_[role=slider]]:border-amber-600"
          />
        </div>

        {/* Instrumental toggle */}
        <div className="space-y-2">
          <label className="text-sm text-zinc-400">Type</label>
          <div className="flex rounded-md overflow-hidden border border-zinc-700">
            <button
              onClick={() => setInstrumental(true)}
              disabled={isRunning}
              className={`px-3 py-1.5 text-sm transition-colors ${
                instrumental
                  ? "bg-amber-500/20 text-amber-400 border-r border-zinc-700"
                  : "bg-zinc-900/50 text-zinc-500 border-r border-zinc-700 hover:text-zinc-300"
              }`}
            >
              🎹 Instrumental
            </button>
            <button
              onClick={() => setInstrumental(false)}
              disabled={isRunning}
              className={`px-3 py-1.5 text-sm transition-colors ${
                !instrumental
                  ? "bg-amber-500/20 text-amber-400"
                  : "bg-zinc-900/50 text-zinc-500 hover:text-zinc-300"
              }`}
            >
              🎤 Vocal
            </button>
          </div>
        </div>

        {/* Mood selector */}
        <div className="space-y-2">
          <label className="text-sm text-zinc-400">Mood</label>
          <Select
            value={mood || ""}
            onValueChange={(val) => setMood(val as Mood)}
            disabled={isRunning}
          >
            <SelectTrigger className="w-[160px] bg-zinc-900/50 border-zinc-700 text-zinc-200">
              <SelectValue placeholder="Any mood" />
            </SelectTrigger>
            <SelectContent className="bg-zinc-900 border-zinc-700">
              {MOOD_OPTIONS.map((option) => (
                <SelectItem
                  key={option.value}
                  value={option.value}
                  className="text-zinc-200 focus:bg-zinc-800 focus:text-amber-400"
                >
                  {option.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Generate button */}
        <Button
          onClick={handleSubmit}
          disabled={isEmpty || isRunning}
          className="bg-amber-500 hover:bg-amber-600 text-zinc-900 font-semibold px-6 disabled:opacity-40"
        >
          {isRunning ? (
            <span className="flex items-center gap-2">
              <span className="animate-spin">⏳</span> Generating...
            </span>
          ) : (
            "🎵 Generate"
          )}
        </Button>
      </div>
    </div>
  );
}
