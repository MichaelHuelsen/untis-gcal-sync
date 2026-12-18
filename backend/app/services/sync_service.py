"""Sync flow shared by the CLI and the API."""
import logging
from dataclasses import asdict
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import gcal
import untis

from ..models.domain import KidResult, RunResult, SyncOptions
from .logging_service import scrub, secrets_of

log = logging.getLogger("sync")


def _lesson_dict(l) -> dict:
    return {
        "start": l.start.isoformat(),
        "end": l.end.isoformat(),
        "subject": l.subject,
        "teachers": l.teachers,
        "rooms": l.rooms,
        "cancelled": l.cancelled,
    }


def run_sync(cfg: dict, opts: SyncOptions, emit=lambda step, message, **kw: None, today: date | None = None,
             interactive_auth: bool = True) -> RunResult:
    """Fetch every kid's week and (unless dry-run) write it to Google Calendar.

    `emit(step, message, level=, kid=, counters=, **extra)` receives progress events.
    A failing kid is recorded and the remaining kids still run.
    """
    today = today or date.today()
    tz = cfg["timezone"]
    labels = cfg["labels"]
    secrets = secrets_of(cfg)

    start, end = untis.week_range(today, opts.week)
    end += timedelta(weeks=opts.weeks - 1)  # Friday of the last requested week
    zone = ZoneInfo(tz)
    window_start = datetime.combine(start, time.min, zone)
    window_end = datetime.combine(end + timedelta(days=1), time.min, zone)
    cleanup_cutoff = datetime.combine(untis.week_range(today, 0)[0], time.min, zone)

    result = RunResult(week_start=start.isoformat(), week_end=end.isoformat(), dry_run=opts.dry_run)
    emit("run_started", f"Weeks {start} .. {end}", counters={"kids": len(cfg["kids"]), "weeks": opts.weeks})

    svc = None
    for kid in cfg["kids"]:
        name = kid["name"]
        kr = KidResult(name=name)
        result.kids.append(kr)
        try:
            lessons = untis.fetch_week(kid, start, end, labels["unknown_subject"], raw=opts.raw)
            kr.fetched = len(lessons)
            if opts.dry_run:
                kr.lessons = [_lesson_dict(l) for l in lessons]
            emit("kid_fetch_done", f"fetched {len(lessons)} lessons", kid=name,
                 counters={"fetched": len(lessons)}, lessons=kr.lessons if opts.dry_run else None)
            if opts.dry_run:
                kr.status = "ok"
                continue

            svc = svc or gcal.service(interactive=interactive_auth)
            kr.calendar = f"{labels['calendar_prefix']} {name}"
            cal_id, kr.calendar_created = gcal.get_or_create_calendar(svc, kr.calendar, tz)
            stats = gcal.replace_week(svc, cal_id, lessons, window_start, window_end, tz, labels)
            kr.deleted, kr.inserted = stats["deleted"], stats["inserted"]
            emit("kid_sync_done",
                 f"synced -> '{kr.calendar}' ({'created' if kr.calendar_created else 'existing'})",
                 kid=name, counters={"deleted": kr.deleted, "inserted": kr.inserted})

            if not opts.keep_past:
                tagged_only = not opts.prune_all
                kr.duplicates_pruned = gcal.prune_duplicates(svc, cal_id, cleanup_cutoff, tagged_only=tagged_only)
                kr.past_pruned = gcal.prune_before(svc, cal_id, cleanup_cutoff, tagged_only=tagged_only)
                emit("cleanup_done",
                     f"cleanup done ({'all events' if opts.prune_all else 'sync-created events'})",
                     kid=name, counters={"duplicates": kr.duplicates_pruned, "pastFullWeeks": kr.past_pruned})
            kr.status = "ok"
        except Exception as e:
            kr.status = "failed"
            kr.error = _sanitize(e, secrets)
            result.status = "failed"
            emit("kid_failed", kr.error, level="error", kid=name)

    if result.status == "failed":
        emit("run_failed", "one or more kids failed", level="error")
    emit("run_finished", f"status={result.status}", counters={"kids": len(result.kids)})
    return result


def _sanitize(e: Exception, secrets) -> str:
    if isinstance(e, gcal.AuthRequired):
        return "Google authorization required"
    return scrub(f"{type(e).__name__}: {e}", secrets)[:300]


def result_dict(result: RunResult) -> dict:
    return asdict(result)
