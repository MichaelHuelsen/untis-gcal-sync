from fastapi import APIRouter, HTTPException

from ..services import auth_service, config_service
from .deps import load_cfg_or_409

router = APIRouter(prefix="/api", tags=["auth"])


@router.get("/auth/google")
def google_status():
    return auth_service.google_status()


@router.post("/auth/google/start", status_code=202)
def google_start():
    """Starts the browser consent flow on the machine running the server."""
    try:
        started = auth_service.start_google_flow()
    except FileNotFoundError:
        raise HTTPException(409, "credentials.json missing; see README step 2") from None
    return {"started": started}


@router.get("/students/resolve")
def resolve_students(kid: str):
    cfg = load_cfg_or_409()
    match = next((k for k in cfg["kids"] if k["name"] == kid), None)
    if not match:
        raise HTTPException(404, "Unknown kid")
    try:
        return auth_service.resolve_students(match)
    except Exception as e:
        from ..services.logging_service import scrub, secrets_of
        raise HTTPException(502, scrub(f"WebUntis lookup failed: {type(e).__name__}", secrets_of(cfg))) from None
