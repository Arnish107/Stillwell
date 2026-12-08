"""Security headers and a small in-memory rate limiter. No request content is ever logged."""
from __future__ import annotations

import time
from collections import defaultdict, deque

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from . import config

CSP = (
    "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; media-src 'self' blob:; font-src 'self'; connect-src 'self'; "
    "object-src 'none'; base-uri 'self'; form-action 'self'; "
    "frame-ancestors 'self' https://huggingface.co https://*.hf.space"
)


class SecurityHeaders(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        resp = await call_next(request)
        h = resp.headers
        h["Content-Security-Policy"] = CSP
        h["X-Content-Type-Options"] = "nosniff"
        h["Referrer-Policy"] = "no-referrer"
        h["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=(), payment=(), usb=()"
        h["Cross-Origin-Opener-Policy"] = "same-origin"
        h["Strict-Transport-Security"] = "max-age=31536000"
        if request.url.path.startswith("/api/"):
            h["Cache-Control"] = "no-store"  # health-related responses are never cached
        return resp


def client_ip(request) -> str:
    # Behind one trusted proxy (Hugging Face), the last X-Forwarded-For entry is the one the proxy added.
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


class RateLimit(BaseHTTPMiddleware):
    """Sliding one-minute window per client address for the heavy endpoints."""

    def __init__(self, app, limit: int = config.RATE_LIMIT_PER_MIN):
        super().__init__(app)
        self.limit = limit
        self.hits: dict[str, deque] = defaultdict(deque)

    async def dispatch(self, request, call_next):
        if request.method == "POST" and request.url.path.startswith(("/api/analyze", "/api/preview")):
            now = time.monotonic()
            q = self.hits[client_ip(request)]
            while q and now - q[0] > 60:
                q.popleft()
            if len(q) >= self.limit:
                return JSONResponse(
                    {"error": {"code": "rate_limited", "message": "That is a lot of requests in a short time. Please wait a minute and try again."}},
                    status_code=429, headers={"Retry-After": "60"},
                )
            q.append(now)
            if len(self.hits) > 5000:  # bound memory
                for k in [k for k, v in self.hits.items() if not v or now - v[-1] > 60]:
                    self.hits.pop(k, None)
        return await call_next(request)
