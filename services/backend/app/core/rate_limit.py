"""Small in-memory sliding-window rate limiter.

Suitable for a single backend instance (the documented deployment). For
multi-instance deployments swap this for Redis, keeping the same key strategy.
"""

from __future__ import annotations

import hashlib
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse


class SlidingWindowLimiter:
    def __init__(self, limit_per_minute: int, window_seconds: int = 60) -> None:
        self.limit = limit_per_minute
        self.window = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def key_for(self, request: Request) -> str:
        authorization = request.headers.get("authorization", "")
        if authorization.startswith("Bearer ") and len(authorization) > 20:
            digest = hashlib.sha256(authorization.encode("utf-8")).hexdigest()[:16]
            return f"token:{digest}"
        client = request.client.host if request.client else "unknown"
        return f"ip:{client}"

    def allow(self, key: str) -> tuple[bool, int]:
        if self.limit <= 0:
            return True, 0
        now = time.time()
        hits = self._hits[key]
        while hits and hits[0] <= now - self.window:
            hits.popleft()
        if len(hits) >= self.limit:
            retry_after = max(1, int(self.window - (now - hits[0])))
            return False, retry_after
        hits.append(now)
        return True, 0


async def rate_limit_middleware(request: Request, call_next):
    limiter: SlidingWindowLimiter = request.app.state.limiter
    if request.url.path.endswith("/health") or request.method == "OPTIONS":
        return await call_next(request)
    allowed, retry_after = limiter.allow(limiter.key_for(request))
    if not allowed:
        return JSONResponse(
            status_code=429,
            content={
                "detail": "Too many requests. Please wait a moment and try again.",
                "code": "rate_limited",
            },
            headers={"Retry-After": str(retry_after)},
        )
    return await call_next(request)
