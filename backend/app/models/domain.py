"""Plain domain objects shared by the CLI and the API."""
from dataclasses import dataclass, field


@dataclass
class SyncOptions:
    week: int | None = None  # starting week; None = default (upcoming week on Sat/Sun)
    weeks: int = 1  # number of consecutive weeks to sync
    dry_run: bool = False
    keep_past: bool = False
    prune_all: bool = False
    raw: bool = False


@dataclass
class KidResult:
    name: str
    status: str = "pending"  # pending | ok | failed
    fetched: int = 0
    deleted: int = 0
    inserted: int = 0
    duplicates_pruned: int = 0
    past_pruned: int = 0
    calendar: str | None = None
    calendar_created: bool = False
    error: str | None = None
    lessons: list[dict] = field(default_factory=list)  # filled for dry runs


@dataclass
class RunResult:
    week_start: str = ""
    week_end: str = ""
    dry_run: bool = False
    status: str = "ok"  # ok | failed
    kids: list[KidResult] = field(default_factory=list)
