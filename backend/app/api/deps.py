from fastapi import HTTPException

from ..services import config_service
from ..storage.run_store import RunStore

store = RunStore()


def load_cfg_or_409() -> dict:
    try:
        cfg = config_service.load_config()
    except FileNotFoundError:
        raise HTTPException(409, "No config yet; save one first") from None
    except ValueError:
        raise HTTPException(500, "config.toml is not valid TOML") from None
    return cfg
