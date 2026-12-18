from fastapi import APIRouter

from ..services import auth_service, config_service as cs

router = APIRouter(prefix="/api", tags=["status"])


@router.get("/health")
def health():
    return {
        "ok": True,
        "configExists": cs.CONFIG.exists(),
        "google": auth_service.google_status(),
    }
