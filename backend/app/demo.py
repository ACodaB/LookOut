"""Demo mode guard: read-only API, with rate-limited search."""
import time
from collections import defaultdict, deque

from fastapi.responses import JSONResponse

from app.config import settings

ALLOWED_POSTS = {"/jobs/search"}   # the only write-style route that stays open
SEARCH_LIMIT = 30                  # searches per IP ...
WINDOW_S = 600                     # ... per 10 minutes
_hits: dict = defaultdict(deque)


def _client_ip(request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _reply(request, status: int, detail: str) -> JSONResponse:
    # Added by hand so the browser shows the message instead of a CORS error.
    origin = request.headers.get("origin")
    headers = {"Access-Control-Allow-Origin": origin} if origin else {}
    return JSONResponse({"detail": detail}, status_code=status, headers=headers)


def install(app) -> None:
    if not settings.demo_mode:
        return

    @app.middleware("http")
    async def demo_guard(request, call_next):
        method = request.method
        path = request.url.path.rstrip("/") or "/"
        if method in ("GET", "HEAD", "OPTIONS"):
            return await call_next(request)
        if method == "POST" and path in ALLOWED_POSTS:
            now = time.monotonic()
            q = _hits[_client_ip(request)]
            while q and now - q[0] > WINDOW_S:
                q.popleft()
            if len(q) >= SEARCH_LIMIT:
                return _reply(request, 429, "Too many searches. Try again in a few minutes.")
            q.append(now)
            return await call_next(request)
        return _reply(request, 403, "This action is disabled in the demo. Run the app locally to use it.")