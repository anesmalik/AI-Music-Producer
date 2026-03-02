# AI Music Producer — Frontend

Next.js 16 frontend for the AI Music Producer Agent. Connects to the FastAPI backend via Server-Sent Events for real-time pipeline progress.

## Stack

- **Next.js 16** + **React 19**
- **Tailwind CSS 4** + **shadcn/ui**
- **Clerk** for authentication
- **TypeScript 5**

## Setup

```bash
npm install
```

Create `.env.local`:

```env
NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY=pk_test_...
CLERK_SECRET_KEY=sk_test_...
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## Development

```bash
npm run dev       # Start dev server on http://localhost:3000
npm run build     # Production build
npm run lint      # Run ESLint
```

See the [root README](../README.md) for full project setup and API documentation.
