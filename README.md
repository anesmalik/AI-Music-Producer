# AI Music Producer Agent

A multi-agent system that turns natural language prompts into AI-generated music. Describe the track you want, and the pipeline composes a structured brief, validates it, and generates audio via the ElevenLabs Music API, all streamed to the UI in real time.

**No music knowledge required.** You don't need to know what BPM, key signatures, or chord progressions are. Just describe what you want in plain English: _"a relaxing piano piece for reading"_ or _"an aggressive trap beat with heavy bass"_, and the AI handles all the musical decisions for you.

---

## Who Is This For?

### Beginners & Non-Musicians
If you've never produced music before, this is a great starting point. You interact entirely through natural language. The system translates your words into professional music production concepts (genre, tempo, key, instrumentation, song structure) and shows you exactly what it decided and why, so you learn while you create.

Before any audio is generated, the UI shows you the full **Music Brief** the AI composed from your prompt:

```
Title:        Late Night Drive
Genre:        Lo-Fi Hip Hop
BPM:          78
Key:          D Minor
Instruments:  Rhodes piano, vinyl crackle, muted drums, upright bass
Mood:         Melancholic, nostalgic
Structure:    Intro (8 bars) → Main loop (32 bars) → Outro (8 bars)
```

You can see the reviewer's quality score and its reasoning before the track is even generated. This transparency helps beginners understand what makes a musical idea coherent, and what to adjust if they want something different.

### What Quality to Expect
The generated audio is produced by **ElevenLabs' Music API**, one of the leading AI music generation models. Quality characteristics:

- Tracks are **30 seconds to 5 minutes** long
- Output is a **stereo MP3** at standard quality
- The AI handles arrangement, mixing, and mastering automatically
- Instrumental tracks tend to have the highest consistency
- Vocal tracks work best with a clear mood and style prompt
- Complex arrangements (many instruments, tempo changes) may vary. The **Reviewer agent** catches and retries these cases before generation

The **Refine** button lets you iterate: _"make it more upbeat"_, _"add a guitar solo"_, _"shorter intro"_. Each refinement preserves what worked in the previous brief and only adjusts what you asked to change.

---

## How It Works

```
 You type:  "a sad cinematic orchestral piece, 90 seconds"
    │
    ▼
┌──────────────────────────────────────────────────────────┐
│  Step 1: Content Guard                                   │
│  Checks your prompt is safe and appropriate.             │
│  Dark themes, mature genres (metal, rap) are all fine.   │
└────────────────────────┬─────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│  Step 2: Composer  (GPT-4o-mini)                         │
│  Translates your words into a full Music Brief:          │
│    • Genre, BPM, musical key                             │
│    • Instruments and their roles                         │
│    • Song structure (intro, verse, chorus, outro)        │
│    • Lyrics outline (if vocal)                           │
│    • Optimised prompt string for the generation API      │
│  You see this brief in the UI before audio starts.       │
└────────────────────────┬─────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│  Step 3: Reviewer  (GPT-4o-mini)                         │
│  Scores the brief 0-100 for musical quality:             │
│    • Does the BPM match the genre?                       │
│    • Does the key match the mood?                        │
│    • Are the instruments authentic together?             │
│    • Is the prompt clear enough for good generation?     │
│  Score >= 70 → approved and moves forward                │
│  Score < 70 → Composer retries with the feedback (x2)   │
│  You see the score and reasoning in the UI.              │
└────────────────────────┬─────────────────────────────────┘
                         │
                         ▼
┌──────────────────────────────────────────────────────────┐
│  Step 4: ElevenLabs Music API                            │
│  Generates the actual audio from the approved brief.     │
│  Takes ~30-60 seconds. Returns a stereo MP3.             │
└────────────────────────┬─────────────────────────────────┘
                         │
                         ▼
         Audio plays in the browser. Hit "Refine"
         to adjust and iterate on the same brief.
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| LLM Agents | OpenAI GPT-4o-mini |
| Agent Orchestration | LangGraph |
| Music Generation | ElevenLabs Music API |
| Backend | FastAPI + Uvicorn |
| Frontend | Next.js 16 + React 19 |
| UI Components | shadcn/ui + Radix UI + Tailwind CSS 4 |
| Auth | Clerk (JWT + OAuth) |
| Streaming | Server-Sent Events (SSE) |
| Data Validation | Pydantic v2 (backend) + TypeScript 5 (frontend) |

---

## Project Structure

```
Music_Producer/
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, static files, startup
│   │   ├── config.py             # Settings loaded from .env via pydantic-settings
│   │   ├── models/
│   │   │   └── schemas.py        # Pydantic models (MusicRequest, MusicBrief, etc.)
│   │   ├── agents/
│   │   │   ├── composer.py       # Prompt → structured MusicBrief
│   │   │   ├── reviewer.py       # Scores and approves briefs
│   │   │   └── content_guard.py  # Safety filter
│   │   ├── graph/
│   │   │   └── workflow.py       # LangGraph state machine
│   │   ├── api/
│   │   │   └── generate.py       # POST /api/generate - SSE streaming endpoint
│   │   ├── services/
│   │   │   ├── elevenlabs.py     # ElevenLabs Music API client
│   │   │   └── cleanup.py        # Background task: deletes audio files > 24h
│   │   └── middleware/
│   │       └── auth.py           # Clerk JWT validation middleware
│   ├── requirements.txt
│   └── generated_audio/          # MP3 output directory (auto-created)
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx          # Main page (auth gate + component layout)
│   │   │   └── layout.tsx        # Root layout with Clerk provider
│   │   ├── components/
│   │   │   ├── prompt-input.tsx  # Prompt form (duration, mood, instrumental)
│   │   │   ├── stage-progress.tsx# Live pipeline progress display
│   │   │   ├── brief-card.tsx    # Structured brief viewer
│   │   │   └── audio-player.tsx  # Playback + refine button
│   │   ├── hooks/
│   │   │   └── use-sse.ts        # SSE streaming hook
│   │   └── lib/
│   │       ├── types.ts          # TypeScript mirrors of backend schemas
│   │       └── utils.ts          # Utility functions
│   ├── package.json
│   └── next.config.ts
│
└── README.md
```

---

## Prerequisites

- Python 3.11+
- Node.js 18+
- API keys for: **OpenAI**, **ElevenLabs**
- (Optional) A **Clerk** account for authentication

---

## Setup

### 1. Clone the repo

```bash
git clone <repo-url>
cd Music_Producer
```

### 2. Backend

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create environment file
cp .env.example .env
# Edit .env and fill in your API keys (see Environment Variables below)
```

### 3. Frontend

```bash
cd frontend
npm install
```

---

## Environment Variables

Create `backend/.env`:

```env
# Required
OPENAI_API_KEY=sk-...
ELEVENLABS_API_KEY=sk_...

# Auth - optional for local dev, required for production
CLERK_SECRET_KEY=sk_test_...
CLERK_PUBLISHABLE_KEY=pk_test_...

# Optional overrides
CORS_ORIGINS=http://localhost:3000
LLM_MODEL=gpt-4o-mini
MAX_GENERATIONS_PER_HOUR=5
```

Create `frontend/.env.local`:

```env
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_...
CLERK_SECRET_KEY=sk_test_...
NEXT_PUBLIC_API_URL=http://localhost:8000
```

> If `CLERK_SECRET_KEY` is not set in the backend `.env`, the auth middleware runs in dev mode and accepts all requests as `anonymous`.

---

## Running the App

### Backend

```bash
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API available at `http://localhost:8000`
Interactive docs at `http://localhost:8000/docs`

### Frontend

```bash
cd frontend
npm run dev
```

App available at `http://localhost:3000`

---

## API Reference

### `POST /api/generate`

Accepts a music request and returns a Server-Sent Events stream.

**Request body:**
```json
{
  "prompt": "chill lo-fi beat for late night studying",
  "duration": 120,
  "instrumental": true,
  "mood": "chill",
  "previous_brief": null
}
```

| Field | Type | Description |
|---|---|---|
| `prompt` | string | Natural language description of the desired track |
| `duration` | integer | Track length in seconds (15-300) |
| `instrumental` | boolean | `true` to skip vocals |
| `mood` | string | One of: `chill`, `energetic`, `dark`, `happy`, `sad`, `epic`, `romantic`, `angry` |
| `previous_brief` | object \| null | Pass the last `MusicBrief` to iterate on a previous generation |

**SSE event stream:**
```
event: stage_update
data: {"stage": "content_check", "message": "Checking content safety...", ...}

event: stage_update
data: {"stage": "composing", "brief": {...}, "retry_count": 0, ...}

event: stage_update
data: {"stage": "reviewing", "review": {"score": 85, "approved": true, ...}, ...}

event: stage_update
data: {"stage": "generating", "results": [{"audio_url": "/audio/abc123.mp3", ...}], ...}

event: complete
data: {"stage": "complete", "message": "Complete!", ...}
```

**Error event:**
```
event: error
data: {"stage": "failed", "error": "Content rejected: ...", ...}
```

---

### `GET /audio/<filename>.mp3`

Serves a generated audio file. Files are automatically deleted after 24 hours.

### `GET /health`

```json
{ "status": "healthy", "service": "music-producer-agent" }
```

---

## Tips for Better Results

### Writing Good Prompts
You don't need technical music knowledge, but a bit more detail in your prompt produces noticeably better output.

| Instead of... | Try... |
|---|---|
| `"a happy song"` | `"an upbeat acoustic pop song with ukulele and clapping, summer vibes"` |
| `"something dark"` | `"a dark cinematic score with low strings and distant choir, building tension"` |
| `"hip hop beat"` | `"a 90s boom-bap beat with sampled horns, vinyl crackle, and punchy kick drum"` |
| `"relaxing music"` | `"a slow ambient piano piece in a minor key, sparse notes, lots of silence"` |

### Mood Options
The mood selector pre-sets the emotional direction for the Composer:

| Mood | What it influences |
|---|---|
| `chill` | Slower BPM, softer instruments, minimal structure |
| `energetic` | Higher BPM, driving rhythm, layered instrumentation |
| `dark` | Minor keys, lower register instruments, dense textures |
| `happy` | Major keys, brighter timbres, faster feel |
| `sad` | Minor keys, sparse arrangement, slower tempo |
| `epic` | Large orchestration, dynamic swells, cinematic structure |
| `romantic` | Warm tones, expressive melodies, moderate tempo |
| `angry` | Distorted or heavy instruments, aggressive rhythm patterns |

### Iterating with Refine
After a generation completes, the **Refine** button lets you build on it rather than starting over. The previous Music Brief is sent as context, so the Composer only adjusts what you ask for:

- _"make the tempo faster"_
- _"replace the piano with synth pads"_
- _"add a drum break in the middle"_
- _"make the outro longer and fade out slowly"_

Each refinement goes through the full pipeline again (Composer → Reviewer → Generator), so quality checks still apply.

---

## Key Design Decisions

**SSE over WebSockets** - The pipeline is one-directional (server → client), so SSE is simpler, works through proxies, and auto-reconnects without the overhead of a WebSocket connection.

**Reviewer before generation** - Running a cheap LLM validation step before the expensive ElevenLabs call catches poor briefs early and improves output quality.

**Stateless iteration** - No database. The frontend holds the `previous_brief` in memory and sends it with the next request. The Composer uses it as context to modify rather than rebuild from scratch.

**LangGraph for orchestration** - Provides native conditional routing and retry loops, making the compose → review → retry cycle clean and inspectable.

**Audio cleanup service** - A background asyncio task runs hourly and deletes MP3 files older than 24 hours, preventing unbounded disk growth.
