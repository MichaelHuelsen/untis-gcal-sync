"""In-memory run registry with a small on-disk history (summaries only, no secrets)."""
import json
import os
import threading
import time
import uuid
from pathlib import Path

HISTORY_DIR = Path(os.environ.get("UNTIS_SYNC_RUNS", Path(__file__).resolve().parents[3] / "runs"))
KEEP = 50


class RunStore:
    def __init__(self, history_dir: Path | None = HISTORY_DIR):
        self._lock = threading.Lock()
        self._runs: dict[str, dict] = {}
        self._order: list[str] = []
        self._dir = history_dir
        self._load_history()

    def _load_history(self):
        if not self._dir or not self._dir.exists():
            return
        for p in sorted(self._dir.glob("*.json"))[-KEEP:]:
            try:
                run = json.loads(p.read_text())
            except (OSError, ValueError):
                continue
            self._runs[run["runId"]] = run
            self._order.append(run["runId"])

    def create(self, options: dict) -> str | None:
        """New run id, or None if one is already running."""
        with self._lock:
            if any(r["status"] == "running" for r in self._runs.values()):
                return None
            run_id = uuid.uuid4().hex[:12]
            self._runs[run_id] = {"runId": run_id, "status": "running", "options": options,
                                  "events": [], "summary": None}
            self._order.append(run_id)
            return run_id

    def add_event(self, run_id: str, event: dict) -> None:
        with self._lock:
            self._runs[run_id]["events"].append(event)

    def finish(self, run_id: str, status: str, summary: dict | None) -> None:
        with self._lock:
            run = self._runs[run_id]
            run.update(status=status, summary=summary)
            self._persist(run)
            while len(self._order) > KEEP:
                self._runs.pop(self._order.pop(0), None)

    def _persist(self, run: dict) -> None:
        if not self._dir:
            return
        self._dir.mkdir(exist_ok=True)
        data = {k: v for k, v in run.items() if k != "events"}
        (self._dir / f"{time.time_ns()}-{run['runId']}.json").write_text(json.dumps(data))

    def get(self, run_id: str) -> dict | None:
        with self._lock:
            run = self._runs.get(run_id)
            return dict(run, events=list(run["events"])) if run else None

    def events_since(self, run_id: str, index: int) -> tuple[list[dict], str] | None:
        with self._lock:
            run = self._runs.get(run_id)
            return (run["events"][index:], run["status"]) if run else None

    def list(self) -> list[dict]:
        with self._lock:
            return [{k: v for k, v in self._runs[i].items() if k != "events"} for i in reversed(self._order)]
