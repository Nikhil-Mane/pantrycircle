"""CSRF protection and a request size limit."""

import contextlib

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.core.errors import problem_response

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
CSRF_HEADER = "x-pantrycircle-csrf"


class CsrfMiddleware:
    """State-changing requests need an allowed Origin and a custom header.

    Other sites cannot send the header without a CORS preflight, and CORS is not enabled.
    """

    def __init__(self, app: ASGIApp, *, allowed_origins: frozenset[str]) -> None:
        self.app = app
        self.allowed_origins = allowed_origins

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] not in SAFE_METHODS:
            headers = Headers(scope=scope)
            if headers.get("origin") not in self.allowed_origins or CSRF_HEADER not in headers:
                response = problem_response(403, "csrf_failed", "The request was blocked.")
                await response(scope, receive, send)
                return
        await self.app(scope, receive, send)


class _BodyTooLargeError(Exception):
    pass


class BodySizeLimitMiddleware:
    """Counts bytes as they arrive, so a missing or false Content-Length cannot bypass it."""

    def __init__(self, app: ASGIApp, *, max_bytes: int, larger: dict[str, int]) -> None:
        """`larger` raises the limit for paths that end with the given text."""
        self.app = app
        self.max_bytes = max_bytes
        self.larger = larger

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        max_bytes = next(
            (size for suffix, size in self.larger.items() if scope["path"].endswith(suffix)),
            self.max_bytes,
        )
        received = 0
        too_large = False

        async def limited_receive() -> Message:
            nonlocal received, too_large
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > max_bytes:
                    too_large = True
                    raise _BodyTooLargeError
            return message

        async def guarded_send(message: Message) -> None:
            # The framework may turn the read error into its own reply, which is replaced below.
            if not too_large:
                await send(message)

        with contextlib.suppress(_BodyTooLargeError):
            await self.app(scope, limited_receive, guarded_send)
        if too_large:
            response = problem_response(413, "payload_too_large", "The upload is too large.")
            await response(scope, receive, send)
