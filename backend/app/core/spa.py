"""Serve the built React app from the same origin as the API."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException
from starlette.responses import Response
from starlette.types import Scope

RESERVED_PREFIXES = ("api", "ws")


class ImmutableStaticFiles(StaticFiles):
    """Build assets have content hashes in their names, so browsers may cache them for long."""

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        return response


def mount_spa(app: FastAPI, static_dir: Path) -> None:
    """Register this after all API routes, because it matches every remaining GET path."""
    root = static_dir.resolve()
    app.mount("/assets", ImmutableStaticFiles(directory=root / "assets"), name="assets")

    # A sync route runs in a thread pool, so file system checks do not block the event loop.
    @app.get("/{path:path}", include_in_schema=False)
    def serve_spa(path: str) -> FileResponse:
        if path.split("/", 1)[0] in RESERVED_PREFIXES:
            raise HTTPException(status_code=404, detail="Not Found")
        requested = (root / path).resolve()
        # The containment check blocks path traversal such as "../".
        if requested.is_relative_to(root) and requested.is_file():
            return FileResponse(requested)
        # Any other path is a React route.
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})
