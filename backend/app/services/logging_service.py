"""Structured run events and secret scrubbing."""
import logging
from datetime import datetime, timezone

REDACTED = "***"


def scrub(text: str, secrets) -> str:
    for s in secrets:
        if s:
            text = text.replace(s, REDACTED)
    return text


def secrets_of(cfg: dict) -> list[str]:
    """Values that must never appear in logs or responses."""
    return [k.get("password", "") for k in cfg.get("kids", [])]


def make_event(run_id, step, message, *, level="info", kid=None, counters=None, **extra) -> dict:
    return {
        "runId": run_id,
        "ts": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "step": step,
        "level": level,
        "kid": kid,
        "message": message,
        "counters": counters or {},
        **extra,
    }


class ScrubFilter(logging.Filter):
    """Redacts known secrets from every log record (CLI and server)."""

    def __init__(self, secrets):
        super().__init__()
        self.secrets = secrets

    def filter(self, record):
        record.msg = scrub(record.getMessage(), self.secrets)
        record.args = ()
        return True
