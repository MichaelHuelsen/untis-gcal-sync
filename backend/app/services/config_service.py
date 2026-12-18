"""Load, validate and save config.toml (format unchanged from the CLI)."""
import json
import os
import stat
import tomllib
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ROOT = Path(__file__).resolve().parents[3]
CONFIG = Path(os.environ.get("UNTIS_SYNC_CONFIG", ROOT / "config.toml"))

# Overridable in config.toml under [labels]. Changing calendar_prefix makes the
# script create/use differently named calendars.
DEFAULT_LABELS = {
    "calendar_prefix": "Timetable",
    "cancelled_suffix": " (cancelled)",
    "teacher_label": "Teacher",
    "unknown_subject": "Lesson",
}
DEFAULT_TZ = "Europe/Berlin"
KID_KEYS = ("name", "server", "school", "username", "password", "student")


def load_config(path: Path | None = None) -> dict:
    """Parsed config with defaults applied; raises FileNotFoundError if absent."""
    cfg = tomllib.loads((path or CONFIG).read_text())
    cfg["timezone"] = cfg.get("timezone", DEFAULT_TZ)
    cfg["labels"] = {**DEFAULT_LABELS, **cfg.get("labels", {})}
    cfg["kids"] = [{"student": "self", **k} for k in cfg.get("kids", [])]
    return cfg


def default_config() -> dict:
    return {"timezone": DEFAULT_TZ, "labels": dict(DEFAULT_LABELS), "kids": []}


def masked(cfg: dict) -> dict:
    """API view of the config: passwords replaced by a has_password flag."""
    return {
        "timezone": cfg["timezone"],
        "labels": cfg["labels"],
        "kids": [
            {**{k: v for k, v in kid.items() if k != "password"}, "has_password": bool(kid.get("password"))}
            for kid in cfg["kids"]
        ],
    }


def validate(cfg: dict) -> list[dict]:
    """Diagnostics for a full config (passwords already merged in)."""
    diags = []

    def err(field, msg, level="error"):
        diags.append({"level": level, "field": field, "message": msg})

    try:
        ZoneInfo(cfg["timezone"])
    except (ZoneInfoNotFoundError, ValueError, KeyError):
        err("timezone", f"Unknown timezone '{cfg.get('timezone')}'")
    for key, val in cfg["labels"].items():
        if key == "calendar_prefix" and not val.strip():
            err("labels.calendarPrefix", "Calendar prefix must not be empty")
    if not cfg["kids"]:
        err("kids", "Add at least one kid")
    seen = set()
    for i, kid in enumerate(cfg["kids"]):
        pre = f"kids[{i}]"
        for key in ("name", "server", "school", "username", "password"):
            if not (kid.get(key) or "").strip():
                err(f"{pre}.{key}", f"{key} is required")
        name = (kid.get("name") or "").strip().lower()
        if name in seen:
            err(f"{pre}.name", "Kid names must be unique (they name the calendars)")
        seen.add(name)
        server = kid.get("server", "")
        if "://" in server or "/" in server:
            err(f"{pre}.server", "Use the bare host name, e.g. xyz.webuntis.com (no https://, no path)")
        student = kid.get("student", "self")
        if student != "self" and not student.isdigit():
            err(f"{pre}.student", "Must be 'self' or a numeric student id")
    return diags


def merge_passwords(incoming: dict, stored: dict | None) -> dict:
    """Fill blank passwords from the stored config (matched by kid name, then index)."""
    old = (stored or {}).get("kids", [])
    by_name = {k["name"]: k for k in old}
    for i, kid in enumerate(incoming["kids"]):
        if not kid.get("password"):
            prev = by_name.get(kid["name"]) or (old[i] if i < len(old) else None)
            kid["password"] = (prev or {}).get("password", "")
    return incoming


def _s(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)  # JSON strings are valid TOML basic strings


def dumps(cfg: dict) -> str:
    out = [f"timezone = {_s(cfg['timezone'])}", "", "[labels]"]
    out += [f"{k} = {_s(v)}" for k, v in cfg["labels"].items()]
    for kid in cfg["kids"]:
        out += ["", "[[kids]]"]
        out += [f"{k} = {_s(kid.get(k, 'self' if k == 'student' else ''))}" for k in KID_KEYS]
    return "\n".join(out) + "\n"


def save_config(cfg: dict, path: Path | None = None) -> None:
    path = path or CONFIG
    tmp = path.with_suffix(".tmp")
    tmp.write_text(dumps(cfg))
    tmp.chmod(0o600)
    tmp.replace(path)


def permission_warnings(paths: list[Path]) -> list[dict]:
    """Warn when secret files are readable by group/others."""
    warns = []
    for p in paths:
        if p.exists() and p.stat().st_mode & (stat.S_IRWXG | stat.S_IRWXO):
            warns.append({
                "level": "warning",
                "field": p.name,
                "message": f"{p.name} is readable by other users; run: chmod 600 {p.name}",
            })
    return warns
