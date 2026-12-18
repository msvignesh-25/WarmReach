"""Cloud entry point. No local demo role issuer is included in the package."""
from pathlib import Path

from mangum import Mangum
from starlette.staticfiles import StaticFiles

from app.main import app


def site(directory):
    # Preserve the original API routes for SDK clients alongside the PWA prefix.
    static = StaticFiles(directory=directory, html=True, check_dir=False)
    shell = {"/", "/index.html", "/mark.svg", "/manifest.webmanifest", "/sw.js"}

    async def dispatch(scope, receive, send):
        if scope["type"] == "http":
            path = scope["path"]
            if path in shell or path.startswith("/assets/"):
                return await static(scope, receive, send)
            if path.startswith("/api/"):
                scope = {**scope, "path": path[4:], "raw_path": path[4:].encode()}
        await app(scope, receive, send)

    return dispatch


handler = Mangum(site(Path(__file__).parent / "public"))
