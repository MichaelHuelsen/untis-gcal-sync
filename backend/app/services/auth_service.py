"""Google authorization status/flow and WebUntis student lookup."""
import threading

import gcal
import untis

_flow_lock = threading.Lock()
_flow_state = {"running": False, "error": None}


def google_status() -> dict:
    return {
        "token": gcal.token_status(),
        "credentialsFile": gcal.CLIENT_SECRET.exists(),
        "flowRunning": _flow_state["running"],
        "flowError": _flow_state["error"],
    }


def start_google_flow() -> bool:
    """Open the local OAuth consent flow in the background; False if already running."""
    if not gcal.CLIENT_SECRET.exists():
        raise FileNotFoundError("credentials.json missing")
    with _flow_lock:
        if _flow_state["running"]:
            return False
        _flow_state.update(running=True, error=None)

    def work():
        try:
            gcal.service(interactive=True)
        except Exception as e:  # sanitized: never echo exception text from the OAuth libs
            _flow_state["error"] = type(e).__name__
        finally:
            _flow_state["running"] = False

    threading.Thread(target=work, daemon=True).start()
    return True


def resolve_students(kid: dict) -> list[dict]:
    return [{"id": i, "name": n} for i, n in untis.list_students(kid)]
