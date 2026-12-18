import threading
import asyncio
import json
from dataclasses import asdict

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from ..models.domain import SyncOptions
from ..models.dto import DryRunRequestDto, RunStartedDto, SyncRequestDto
from ..services import auth_service
from ..services.logging_service import make_event
from ..services.sync_service import result_dict, run_sync
from .deps import load_cfg_or_409, store

router = APIRouter(prefix="/api/sync", tags=["sync"])


@router.post("/dry-run")
def dry_run(body: DryRunRequestDto):
    cfg = load_cfg_or_409()
    result = run_sync(cfg, SyncOptions(week=body.week, weeks=body.weeks, dry_run=True))
    return result_dict(result)


@router.post("/run", response_model=RunStartedDto, response_model_by_alias=True, status_code=202)
def start_run(body: SyncRequestDto):
    cfg = load_cfg_or_409()
    if auth_service.google_status()["token"] in ("missing", "expired"):
        raise HTTPException(409, "Google authorization required")
    opts = SyncOptions(week=body.week, weeks=body.weeks, keep_past=body.keep_past, prune_all=body.prune_all)
    run_id = store.create({"week": body.week, "weeks": body.weeks, "keepPast": body.keep_past, "pruneAll": body.prune_all})
    if run_id is None:
        raise HTTPException(409, "A sync is already running")

    def emit(step, message, **kw):
        store.add_event(run_id, make_event(run_id, step, message, **kw))

    def work():
        try:
            result = run_sync(cfg, opts, emit, interactive_auth=False)
            store.finish(run_id, result.status, result_dict(result))
        except Exception:
            emit("run_failed", "unexpected error", level="error")
            store.finish(run_id, "failed", None)

    threading.Thread(target=work, daemon=True).start()
    return {"run_id": run_id}


@router.get("/runs")
def list_runs():
    return store.list()


@router.get("/runs/{run_id}")
def get_run(run_id: str):
    run = store.get(run_id)
    if not run:
        raise HTTPException(404, "Unknown run")
    return run


@router.get("/stream/{run_id}")
async def stream(run_id: str):
    if store.events_since(run_id, 0) is None:
        raise HTTPException(404, "Unknown run")

    async def gen():
        i = 0
        while True:
            events, status = store.events_since(run_id, i)
            for ev in events:
                yield f"event: {ev['step']}\ndata: {json.dumps(ev)}\n\n"
            i += len(events)
            if status != "running" and not events:
                yield f"event: end\ndata: {json.dumps({'status': status})}\n\n"
                return
            await asyncio.sleep(0.3)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
