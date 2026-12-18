"""FastAPI app. Run from the repo root: uvicorn backend.app.main:app --host 127.0.0.1"""
import os
import sys
from pathlib import Path
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))  # gcal.py / untis.py live in the repo root

from .api import routes_auth, routes_config, routes_status, routes_sync  # noqa: E402

app = FastAPI(title="untis-to-daely-sync", docs_url=None, redoc_url=None)

# Local-only: no CORS, reject foreign Host headers (DNS rebinding) and cross-origin writes.
allowed = os.environ.get("UNTIS_SYNC_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=allowed)


@app.middleware("http")
async def same_origin_writes(request: Request, call_next):
    origin = request.headers.get("origin")
    if request.method not in ("GET", "HEAD", "OPTIONS") and origin:
        origin_host = urlparse(origin).netloc
        request_host = request.headers.get("host")
        # Allow localhost/127.0.0.1 for development (Vite proxy)
        is_localhost = any(x in origin_host for x in ("localhost", "127.0.0.1"))
        is_localhost_request = any(x in request_host for x in ("localhost", "127.0.0.1"))
        if not (is_localhost and is_localhost_request) and origin_host != request_host:
            return JSONResponse({"detail": "Cross-origin request refused"}, status_code=403)
    return await call_next(request)


@app.exception_handler(Exception)
async def sanitized_errors(request: Request, exc: Exception):
    return JSONResponse({"detail": "Internal error"}, status_code=500)


for r in (routes_config, routes_sync, routes_auth, routes_status):
    app.include_router(r.router)

DIST = ROOT / "frontend" / "dist"
if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            return JSONResponse({"detail": "Not found"}, status_code=404)
        f = (DIST / path).resolve()
        return FileResponse(f if f.is_file() and DIST in f.parents else DIST / "index.html")
