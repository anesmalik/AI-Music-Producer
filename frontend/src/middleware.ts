import { clerkMiddleware } from "@clerk/nextjs/server";

/**
 * Clerk middleware for Next.js.
 *
 * This runs on every request and handles session management.
 * The page itself handles what signed-in vs signed-out users see
 * (using <SignedIn> and <SignedOut> components), so we don't
 * need to block any routes here — we just let Clerk manage sessions.
 *
 * File location: frontend/src/middleware.ts
 */

export default clerkMiddleware();

export const config = {
  matcher: [
    // Skip Next.js internals and static files
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    // Always run for API routes
    "/(api|trpc)(.*)",
  ],
};
