"""Fetch a week's timetable from WebUntis."""
import logging
from dataclasses import dataclass
from datetime import date, datetime, timedelta

import webuntis

USER_AGENT = "untis-to-daely-sync"

# python-webuntis logs every API error (e.g. "no right for getTeachers()") even
# when we handle it; real failures still raise, so keep stderr quiet.
logging.getLogger("webuntis").setLevel(logging.CRITICAL)


@dataclass
class Lesson:
    start: datetime
    end: datetime
    subject: str
    teachers: str
    rooms: str
    cancelled: bool


def week_range(today: date, offset_weeks: int | None = None) -> tuple[date, date]:
    """Monday..Friday of the target week.

    Default: on Sat/Sun the *upcoming* week, otherwise the current one.
    """
    monday = today - timedelta(days=today.weekday())
    if offset_weeks is None:
        offset_weeks = 1 if today.weekday() >= 5 else 0
    monday += timedelta(weeks=offset_weeks)
    return monday, monday + timedelta(days=4)


def _session(kid: dict) -> webuntis.Session:
    return webuntis.Session(
        server=kid["server"],
        school=kid["school"],
        username=kid["username"],
        password=kid["password"],
        useragent=USER_AGENT,
    ).login()


_RAW_KEY = {"subjects": "su", "teachers": "te", "rooms": "ro"}


def _names(period, kind: str, name_attrs: tuple[str, ...], blocked: set[str]) -> str:
    """Names for subjects/teachers/rooms of a period.

    Student logins often lack the right to call getTeachers/getRooms/..., so
    prefer names embedded in the raw period, then the library lookup, and
    remember forbidden lookups so we only fail once per run.
    """
    raw = period._data.get(_RAW_KEY[kind], [])
    names = [e.get("longname") or e.get("name") for e in raw] if kind == "subjects" else [e.get("name") for e in raw]
    if names and all(names):
        return ", ".join(names)
    if kind not in blocked:
        try:
            for attr in name_attrs:
                got = [getattr(o, attr) for o in getattr(period, kind)]
                if got:
                    return ", ".join(got)
        except webuntis.errors.RemoteError:
            blocked.add(kind)
    return ", ".join(n for n in names if n)


def fetch_week(kid: dict, start: date, end: date, unknown_subject: str, raw: bool = False) -> list[Lesson]:
    with _session(kid) as s:
        if kid.get("student", "self") == "self":
            periods = s.my_timetable(start=start, end=end)
        else:
            periods = s.timetable_extended(start=start, end=end, student=int(kid["student"]))
        if raw and len(periods):
            print("RAW first period:", periods[0]._data)
        blocked: set[str] = set()
        lessons = []
        for p in periods:
            lessons.append(Lesson(
                start=p.start,
                end=p.end,
                subject=_names(p, "subjects", ("long_name", "name"), blocked) or unknown_subject,
                teachers=_names(p, "teachers", ("name",), blocked),
                rooms=_names(p, "rooms", ("name",), blocked),
                cancelled=(p.code == "cancelled"),
            ))
    return sorted(lessons, key=lambda l: l.start)


def list_students(kid: dict) -> list[tuple[int, str]]:
    with _session(kid) as s:
        return [(st.id, st.name) for st in s.students()]
