"""Request IDs, request logging, security headers and a safe fallback for unexpected errors."""

import logging
import time
import uuid

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import problem_response
from app.core.logging import request_id_var

logger = logging.getLogger(__name__)

CONTENT_SECURITY_POLICY = (
    "default-src 'self'; img-src 'self' data:; object-src 'none'; "
    "base-uri 'self'; frame-ancestors 'none'; form-action 'self'"
)
# The interactive API page loads its assets from a CDN, so the strict policy is skipped there.
DOCS_PATH_PREFIX = "/api/docs"


class RequestContextMiddleware:
    """Plain ASGI middleware, so it adds no overhead to streaming responses."""

    def __init__(self, app: ASGIApp, *, enable_hsts: bool) -> None:
        self.app = app
        self.enable_hsts = enable_hsts

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        # Generated here and never taken from the client, so log entries cannot be forged.
        request_id = uuid.uuid4().hex
        token = request_id_var.set(request_id)
        started_at = time.perf_counter()
        status_code: int | None = None

        async def send_with_headers(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
                self._add_headers(MutableHeaders(scope=message), scope["path"], request_id)
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception:
            logger.exception("Unhandled error")
            if status_code is not None:
                raise  # The response has started, so it cannot be replaced.
            response = problem_response(500, "internal_error", "Something went wrong.")
            await response(scope, receive, send_with_headers)
        finally:
            # The query string is not logged because it may contain tokens.
            logger.info(
                "%s %s -> %s in %.1f ms",
                scope["method"],
                scope["path"],
                status_code,
                (time.perf_counter() - started_at) * 1000,
            )
            request_id_var.reset(token)

    def _add_headers(self, headers: MutableHeaders, path: str, request_id: str) -> None:
        headers["X-Request-ID"] = request_id
        headers["X-Content-Type-Options"] = "nosniff"
        headers["X-Frame-Options"] = "DENY"
        headers["Referrer-Policy"] = "no-referrer"
        # API replies can hold private data. Routes that may be cached set their own value.
        if path.startswith("/api/") and "cache-control" not in headers:
            headers["Cache-Control"] = "no-store"
        if not path.startswith(DOCS_PATH_PREFIX):
            headers["Content-Security-Policy"] = CONTENT_SECURITY_POLICY
        if self.enable_hsts:
            headers["Strict-Transport-Security"] = "max-age=31536000"
