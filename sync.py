"""Sync WebUntis timetables into Google Calendars.

  python sync.py                 # sync all kids (upcoming week on Sat/Sun, else current)
  python sync.py --week N        # force week offset (0=current, 1=next, 2=week after next, ...)
  python sync.py --week 1 --weeks 3   # sync 3 weeks, starting next week
  python sync.py --dry-run       # print lessons, don't touch Google
  python sync.py --keep-past     # skip duplicate + past cleanup
  python sync.py --prune-all     # cleanup also deletes manual events in timetable calendars
  python sync.py -v              # verbose logs
  python sync.py --log-level INFO
  python sync.py students        # list student ids (for parent logins)
"""
import argparse
import logging
import sys
from datetime import date

import untis
from backend.app.models.domain import SyncOptions
from backend.app.services import config_service
from backend.app.services.logging_service import ScrubFilter, secrets_of
from backend.app.services.sync_service import run_sync

# Kept for backwards compatibility with older imports.
CONFIG = config_service.CONFIG
DEFAULT_LABELS = config_service.DEFAULT_LABELS


def configure_logging(log_level: str | None, verbose: int, quiet: bool) -> None:
    if log_level:
        level = getattr(logging, log_level.upper(), logging.INFO)
    elif quiet:
        level = logging.WARNING
    else:
        level = logging.INFO if verbose == 0 else logging.DEBUG

    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )


def log_event(log):
    def emit(step, message, level="info", kid=None, counters=None, lessons=None, **_):
        prefix = f"[{kid}] " if kid else ""
        if step == "kid_fetch_done" and lessons is not None:
            log.info("%sfetched %d lessons", prefix, len(lessons))
            for l in lessons:
                status = " CANCELLED" if l["cancelled"] else ""
                log.info("%s%s-%s %s [%s] %s%s", prefix, l["start"][:16], l["end"][11:16],
                         l["subject"], l["rooms"], l["teachers"], status)
            return
        extra = f" {counters}" if counters and step != "run_started" else ""
        log.log(getattr(logging, level.upper()), "%s%s%s", prefix, message, extra)
    return emit


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", nargs="?", choices=["sync", "students"], default="sync")
    ap.add_argument("--week", type=int, help="week offset (0=current, 1=next, 2=week after next, ...)")
    ap.add_argument("--weeks", type=int, default=1, help="number of consecutive weeks to sync, starting at --week (default 1)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--keep-past", action="store_true", help="don't prune duplicate events or past full weeks")
    ap.add_argument(
        "--prune-all",
        action="store_true",
        help="prune all events (including manual ones) during cleanup; default only prunes sync-created events",
    )
    ap.add_argument("--raw", action="store_true", help="print the first raw period (debugging)")
    ap.add_argument("--log-level", choices=["DEBUG", "INFO", "WARNING", "ERROR"], help="override log level")
    ap.add_argument("-v", "--verbose", action="count", default=0, help="more logs (same as --log-level DEBUG)")
    ap.add_argument("-q", "--quiet", action="store_true", help="warnings/errors only")
    args = ap.parse_args()
    configure_logging(args.log_level, args.verbose, args.quiet)
    log = logging.getLogger("sync")

    cfg = config_service.load_config()
    for h in logging.getLogger().handlers:
        h.addFilter(ScrubFilter(secrets_of(cfg)))

    if args.command == "students":
        for kid in cfg["kids"]:
            log.info("%s %s", kid["name"], untis.list_students(kid))
        return

    opts = SyncOptions(week=args.week, weeks=args.weeks, dry_run=args.dry_run, keep_past=args.keep_past,
                       prune_all=args.prune_all, raw=args.raw)
    result = run_sync(cfg, opts, log_event(log), date.today())
    if result.status != "ok":
        sys.exit(1)


if __name__ == "__main__":
    main()
