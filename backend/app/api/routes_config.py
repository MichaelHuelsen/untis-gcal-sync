import gcal
from fastapi import APIRouter

from ..models.dto import ConfigInDto, ConfigOutDto, ConfigSaveResultDto
from ..services import config_service as cs

router = APIRouter(prefix="/api/config", tags=["config"])


def _current() -> dict:
    try:
        return cs.load_config()
    except FileNotFoundError:
        return cs.default_config()


@router.get("", response_model=ConfigOutDto, response_model_by_alias=True)
def get_config():
    return cs.masked(_current())


@router.put("", response_model=ConfigSaveResultDto, response_model_by_alias=True)
def put_config(body: ConfigInDto):
    incoming = body.model_dump()
    for kid in incoming["kids"]:
        kid["name"] = kid["name"].strip()
    cs.merge_passwords(incoming, _current() if cs.CONFIG.exists() else None)
    diags = cs.validate(incoming)
    if any(d["level"] == "error" for d in diags):
        return {"saved": False, "diagnostics": diags, "config": None}
    cs.save_config(incoming)
    diags += cs.permission_warnings([cs.CONFIG, gcal.TOKEN, gcal.CLIENT_SECRET])
    return {"saved": True, "diagnostics": diags, "config": cs.masked(incoming)}
