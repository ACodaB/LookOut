"""Demo mode guard: read-only API, with rate-limited search and answer scoring."""
import re
import time
from collections import defaultdict, deque

from fastapi.responses import JSONResponse

from app.config import settings

ALLOWED_POSTS = {"/jobs/search"}   # write-style routes that stay open (exact match)
ANSWER_PATH = re.compile(r"^/interview-sessions/\d+/answer$")  # exact: POST only

SEARCH_LIMIT = 30                  # searches per IP ...
WINDOW_S = 600                     # ... per 10 minutes

ANSWER_IP_LIMIT = 5                # AI-scored answers per IP ...
ANSWER_GLOBAL_LIMIT = 100          # ... and for all visitors together ...
ANSWER_WINDOW_S = 24 * 3600        # ... per rolling 24 hours
MAX_ANSWER_BODY = 8000             # bytes; the route itself caps the answer at 1,500 characters

_hits: dict = defaultdict(deque)
_answer_ip: dict = defaultdict(deque)
_answer_all: deque = deque()


def _client_ip(request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _reply(request, status: int, detail: str, extra: dict | None = None) -> JSONResponse:
    # Added by hand so the browser shows the message instead of a CORS error.
    origin = request.headers.get("origin")
    headers = {"Access-Control-Allow-Origin": origin} if origin else {}
    return JSONResponse({"detail": detail, **(extra or {})}, status_code=status, headers=headers)


def _prune(q: deque, now: float, window: float) -> None:
    while q and now - q[0] > window:
        q.popleft()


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
            _prune(q, now, WINDOW_S)
            if len(q) >= SEARCH_LIMIT:
                return _reply(request, 429, "Too many searches. Try again in a few minutes.")
            q.append(now)
            return await call_next(request)

        if method == "POST" and ANSWER_PATH.match(path):
            # Size check from the header only (the body is not read here).
            length = request.headers.get("content-length", "")
            if not length.isdigit():
                return _reply(request, 411, "Content-Length is required.")
            if int(length) > MAX_ANSWER_BODY:
                return _reply(request, 413, "Answer too long for the demo.")

            now = time.monotonic()
            ip_q = _answer_ip[_client_ip(request)]
            _prune(ip_q, now, ANSWER_WINDOW_S)
            _prune(_answer_all, now, ANSWER_WINDOW_S)
            if len(ip_q) >= ANSWER_IP_LIMIT:
                return _reply(request, 429, "You've used today's AI feedback in the demo.",
                              {"demo_limit": "ip"})
            if len(_answer_all) >= ANSWER_GLOBAL_LIMIT:
                return _reply(request, 429, "The demo's daily AI feedback limit has been reached.",
                              {"demo_limit": "global"})
            ip_q.append(now)
            _answer_all.append(now)
            return await call_next(request)

        return _reply(request, 403, "This action is disabled in the demo. Run the app locally to use it.")