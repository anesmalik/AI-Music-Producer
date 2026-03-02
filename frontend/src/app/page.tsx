"use client";

/**
 * Main page - AI Music Producer Agent
 *
 * Wires together: PromptInput, StageProgress, BriefCard, AudioPlayer
 * with the useSSE hook and Clerk authentication.
 *
 * Users must be signed in to generate music.
 *
 * File location: frontend/src/app/page.tsx
 */

import { useRef } from "react";
import {
  SignInButton,
  SignedIn,
  SignedOut,
  UserButton,
  useAuth,
} from "@clerk/nextjs";
import { useSSE } from "@/hooks/use-sse";
import { PromptInput } from "@/components/prompt-input";
import { StageProgress } from "@/components/stage-progress";
import { BriefCard } from "@/components/brief-card";
import { AudioPlayer } from "@/components/audio-player";

export default function Home() {
  const { state, generate, reset } = useSSE();
  const { getToken } = useAuth();
  const inputRef = useRef<HTMLDivElement>(null);

  const isRunning = state.status === "running";
  const showProgress = state.status !== "idle";
  const showBrief = state.brief !== null;
  const showPlayer = state.results.length > 0;

  // Wrap generate to include the auth token
  const handleGenerate = async (request: Parameters<typeof generate>[0]) => {
    const token = await getToken();
    generate(request, token);
  };

  // Scroll back to input for iteration
  const handleRefine = () => {
    inputRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100">
      {/* Background texture */}
      <div className="fixed inset-0 bg-[radial-gradient(circle_at_30%_20%,rgba(245,158,11,0.08),transparent_50%)] pointer-events-none" />

      <div className="relative max-w-3xl mx-auto px-4 py-8 space-y-6">
        {/* Header with auth */}
        <header className="flex items-center justify-between">
          <div className="space-y-1">
            <h1 className="text-2xl font-bold tracking-tight">
              <span className="text-amber-400">🎵</span> Music Producer Agent
            </h1>
            <p className="text-sm text-zinc-500">
              Describe your track — AI handles the production
            </p>
          </div>

          {/* Auth buttons */}
          <div>
            <SignedOut>
              <SignInButton mode="modal">
                <button className="px-4 py-2 text-sm bg-amber-500 hover:bg-amber-600 text-zinc-900 font-semibold rounded-md transition-colors">
                  Sign in
                </button>
              </SignInButton>
            </SignedOut>
            <SignedIn>
              <UserButton
                appearance={{
                  elements: {
                    avatarBox: "w-9 h-9",
                  },
                }}
              />
            </SignedIn>
          </div>
        </header>

        {/* Signed out state — show prompt but block generation */}
        <SignedOut>
          <div ref={inputRef}>
            <PromptInput
              onGenerate={() => {}}
              isRunning={false}
              previousBrief={null}
            />
          </div>
          <div className="text-center py-8 space-y-2">
            <p className="text-zinc-400">Sign in to start generating music</p>
            <SignInButton mode="modal">
              <button className="text-amber-500 hover:text-amber-400 text-sm underline transition-colors">
                Sign in with Google, GitHub, or email
              </button>
            </SignInButton>
          </div>
        </SignedOut>

        {/* Signed in state — full functionality */}
        <SignedIn>
          {/* Input section */}
          <div ref={inputRef}>
            <PromptInput
              onGenerate={handleGenerate}
              isRunning={isRunning}
              previousBrief={state.brief}
            />
          </div>

          {/* Stage progress */}
          {showProgress && (
            <StageProgress
              currentStage={state.stage}
              retryCount={state.retryCount}
            />
          )}

          {/* Error display */}
          {state.error && (
            <div className="bg-red-500/10 border border-red-500/20 rounded-lg p-4 space-y-2">
              <p className="text-sm text-red-300">{state.error}</p>
              <button
                onClick={reset}
                className="text-xs text-red-400/70 hover:text-red-300 underline"
              >
                Try again
              </button>
            </div>
          )}

          {/* Brief card */}
          {showBrief && (
            <BriefCard brief={state.brief} review={state.review} />
          )}

          {/* Audio player */}
          {showPlayer && (
            <AudioPlayer
              result={state.results[0]}
              brief={state.brief}
              onRefine={handleRefine}
            />
          )}
        </SignedIn>

        {/* Footer */}
        <footer className="pt-8 text-center">
          <p className="text-xs text-zinc-700">
            Powered by OpenAI + ElevenLabs + LangGraph
          </p>
        </footer>
      </div>
    </div>
  );
}
