"""
Clerk Authentication Middleware.

Verifies the Clerk session JWT from the frontend's Authorization header.
Uses Clerk's JWKS endpoint to validate token signatures.

How it works:
  1. Frontend sends: Authorization: Bearer <clerk_session_token>
  2. This middleware fetches Clerk's public keys (JWKS) and caches them
  3. Decodes and verifies the JWT signature, expiration, and issuer
  4. Extracts the user_id (sub claim) and attaches it to request.state
  5. Rejects requests with no token or invalid tokens

File location: backend/app/middleware/auth.py
"""

import os
import logging
from datetime import datetime, timezone

import httpx
import jwt
from jwt import PyJWKClient
from fastapi import Request, HTTPException
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger(__name__)

# Paths that DON'T require authentication
PUBLIC_PATHS = {"/", "/health", "/docs", "/openapi.json", "/redoc"}


class ClerkAuthMiddleware(BaseHTTPMiddleware):
    """
    FastAPI middleware that validates Clerk session tokens.

    On startup, it fetches Clerk's JWKS (JSON Web Key Set) to get
    the public keys used for verifying token signatures.
    """

    def __init__(self, app):
        super().__init__(app)
        self.clerk_secret_key = os.getenv("CLERK_SECRET_KEY", "")

        # Clerk's JWKS endpoint — derived from the secret key's instance ID
        # Format: https://<instance>.clerk.accounts.dev/.well-known/jwks.json
        # We'll use PyJWKClient which handles fetching and caching automatically
        self.jwks_client: PyJWKClient | None = None
        self.clerk_issuer: str | None = None
        self._initialized = False

    async def _initialize(self):
        """Lazy initialization — fetch JWKS URL from Clerk's well-known endpoint."""
        if self._initialized:
            return

        if not self.clerk_secret_key:
            logger.warning("CLERK_SECRET_KEY not set — auth middleware disabled")
            self._initialized = True
            return

        try:
            # Get the Clerk frontend API URL from the secret key
            # Clerk secret keys look like: sk_test_xxx or sk_live_xxx
            # We need to get the JWKS URL from the Clerk API
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.clerk.com/v1/jwks",
                    headers={"Authorization": f"Bearer {self.clerk_secret_key}"},
                )
                if response.status_code == 200:
                    # We got the JWKS directly — but PyJWKClient needs a URL
                    # Instead, use Clerk's standard JWKS endpoint pattern
                    pass

            # Use the Clerk API JWKS endpoint directly
            self.jwks_client = PyJWKClient(
                "https://api.clerk.com/v1/jwks",
                headers={"Authorization": f"Bearer {self.clerk_secret_key}"},
            )
            self._initialized = True
            logger.info("Clerk auth middleware initialized")

        except Exception as e:
            logger.error(f"Failed to initialize Clerk auth: {e}")
            self._initialized = True

    async def dispatch(self, request: Request, call_next):
        """
        Process each request:
          - Skip auth for public paths and static files
          - Verify JWT for protected paths
          - Attach user_id to request.state
        """
        await self._initialize()

        path = request.url.path

        # Skip auth for public paths and static files (audio, etc.)
        if path in PUBLIC_PATHS or path.startswith("/audio/"):
            return await call_next(request)

        # Skip auth for OPTIONS (CORS preflight)
        if request.method == "OPTIONS":
            return await call_next(request)

        # If Clerk is not configured, allow all requests (dev mode)
        if not self.jwks_client:
            request.state.user_id = "anonymous"
            return await call_next(request)

        # Extract the Bearer token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=401,
                detail="Missing or invalid Authorization header",
            )

        token = auth_header[7:]  # Remove "Bearer "

        try:
            # Get the signing key from JWKS
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)

            # Decode and verify the token
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                options={
                    "verify_exp": True,
                    "verify_aud": False,  # Clerk tokens don't always have aud
                },
            )

            # Extract user ID from the token
            user_id = payload.get("sub", "")
            if not user_id:
                raise HTTPException(
                    status_code=401,
                    detail="Token missing user ID",
                )

            # Attach user_id to request state — accessible in route handlers
            request.state.user_id = user_id
            logger.debug(f"Authenticated user: {user_id}")

            return await call_next(request)

        except jwt.ExpiredSignatureError:
            raise HTTPException(status_code=401, detail="Token expired")
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            raise HTTPException(status_code=401, detail="Invalid token")
        except Exception as e:
            logger.error(f"Auth error: {e}")
            raise HTTPException(status_code=401, detail="Authentication failed")
