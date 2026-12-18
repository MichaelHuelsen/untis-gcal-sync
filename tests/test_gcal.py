from datetime import datetime
import unittest

import gcal
from untis import Lesson


class _Request:
    def __init__(self, payload):
        self.payload = payload

    def execute(self):
        return self.payload


class _EventsAPI:
    def __init__(self, existing_events=None):
        self.existing_events = existing_events or []
        self.inserted = []
        self.deleted = []

    def list(self, **kwargs):
        items = self.existing_events
        prop = kwargs.get("privateExtendedProperty")
        if prop == "source=untis-sync":
            items = [
                e for e in items
                if e.get("extendedProperties", {}).get("private", {}).get("source") == "untis-sync"
            ]
        time_min = kwargs.get("timeMin")
        time_max = kwargs.get("timeMax")
        if time_min:
            items = [e for e in items if e.get("start", {}).get("dateTime", "") >= time_min]
        if time_max:
            items = [e for e in items if e.get("end", {}).get("dateTime", "") < time_max]
        return _Request({"items": items})

    def insert(self, calendarId, body):
        self.inserted.append({"calendarId": calendarId, "body": body})
        return _Request({})

    def delete(self, calendarId, eventId):
        self.deleted.append({"calendarId": calendarId, "eventId": eventId})
        return _Request({})


class _CalendarListAPI:
    def __init__(self, calendars):
        self.calendars = calendars

    def list(self, pageToken=None):
        return _Request({"items": self.calendars})


class _CalendarsAPI:
    def __init__(self):
        self.inserted = []

    def insert(self, body):
        self.inserted.append(body)
        return _Request({"id": "new-cal"})


class _Service:
    def __init__(self, calendars=None, existing_events=None):
        self._events = _EventsAPI(existing_events)
        self._calendar_list = _CalendarListAPI(calendars or [])
        self._calendars = _CalendarsAPI()

    def events(self):
        return self._events

    def calendarList(self):
        return self._calendar_list

    def calendars(self):
        return self._calendars


class GcalTests(unittest.TestCase):
    def test_get_or_create_calendar_reuses_existing_calendar(self):
        svc = _Service(calendars=[{"summary": "Timetable Anna", "id": "existing-id"}])
        cal_id, created = gcal.get_or_create_calendar(svc, "Timetable Anna", "Europe/Berlin")
        self.assertEqual(cal_id, "existing-id")
        self.assertFalse(created)

    def test_get_or_create_calendar_creates_missing_calendar(self):
        svc = _Service()
        cal_id, created = gcal.get_or_create_calendar(svc, "Timetable Anna", "Europe/Berlin")
        self.assertEqual(cal_id, "new-cal")
        self.assertTrue(created)
        self.assertEqual(svc.calendars().inserted[0], {"summary": "Timetable Anna", "timeZone": "Europe/Berlin"})

    def test_replace_week_replaces_owned_events_and_returns_stats(self):
        svc = _Service(existing_events=[
            {
                "id": "ev-1",
                "start": {"dateTime": "2026-11-16T08:00:00+01:00"},
                "end": {"dateTime": "2026-11-16T08:45:00+01:00"},
                "extendedProperties": {"private": {"source": "untis-sync"}},
            },
            {
                "id": "ev-2",
                "start": {"dateTime": "2026-11-17T08:00:00+01:00"},
                "end": {"dateTime": "2026-11-17T08:45:00+01:00"},
                "extendedProperties": {"private": {"source": "untis-sync"}},
            },
        ])
        lessons = [
            Lesson(
                start=datetime(2026, 11, 16, 8, 0),
                end=datetime(2026, 11, 16, 8, 45),
                subject="Math",
                teachers="Mr. X",
                rooms="101",
                cancelled=False,
            ),
            Lesson(
                start=datetime(2026, 11, 16, 10, 0),
                end=datetime(2026, 11, 16, 10, 45),
                subject="Sports",
                teachers="",
                rooms="Gym",
                cancelled=True,
            ),
        ]

        stats = gcal.replace_week(
            svc,
            "cal-id",
            lessons,
            datetime(2026, 11, 16, 0, 0),
            datetime(2026, 11, 21, 0, 0),
            "Europe/Berlin",
            {"cancelled_suffix": " (cancelled)", "teacher_label": "Teacher"},
        )

        self.assertEqual(stats, {"deleted": 2, "inserted": 2})
        self.assertEqual([d["eventId"] for d in svc.events().deleted], ["ev-1", "ev-2"])
        self.assertEqual(svc.events().inserted[0]["body"]["summary"], "Math")
        self.assertEqual(svc.events().inserted[0]["body"]["description"], "Teacher: Mr. X")
        self.assertEqual(svc.events().inserted[1]["body"]["summary"], "Sports (cancelled)")
        self.assertEqual(svc.events().inserted[1]["body"]["description"], "")

    def test_prune_duplicates_keeps_one_identical_event(self):
        duplicate_a = {
            "id": "dup-a",
            "summary": "Math",
            "location": "101",
            "description": "Teacher: Mr. X",
            "start": {"dateTime": "2026-11-24T08:00:00+01:00"},
            "end": {"dateTime": "2026-11-24T08:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        duplicate_b = {
            "id": "dup-b",
            "summary": "Math",
            "location": "101",
            "description": "Teacher: Mr. X",
            "start": {"dateTime": "2026-11-24T08:00:00+01:00"},
            "end": {"dateTime": "2026-11-24T08:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        distinct = {
            "id": "other",
            "summary": "Sports",
            "location": "Gym",
            "description": "",
            "start": {"dateTime": "2026-11-24T10:00:00+01:00"},
            "end": {"dateTime": "2026-11-24T10:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        svc = _Service(existing_events=[duplicate_a, duplicate_b, distinct])
        removed = gcal.prune_duplicates(svc, "cal-id", datetime(2026, 11, 24, 0, 0))
        self.assertEqual(removed, 1)
        self.assertEqual([d["eventId"] for d in svc.events().deleted], ["dup-b"])

    def test_prune_before_deletes_only_events_before_cutoff(self):
        past = {
            "id": "past",
            "start": {"dateTime": "2026-11-16T08:00:00+01:00"},
            "end": {"dateTime": "2026-11-16T08:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        current = {
            "id": "current",
            "start": {"dateTime": "2026-11-24T08:00:00+01:00"},
            "end": {"dateTime": "2026-11-24T08:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        svc = _Service(existing_events=[past, current])
        removed = gcal.prune_before(svc, "cal-id", datetime.fromisoformat("2026-11-24T00:00:00+01:00"))
        self.assertEqual(removed, 1)
        self.assertEqual([d["eventId"] for d in svc.events().deleted], ["past"])

    def test_prune_before_skips_manual_events_by_default(self):
        manual_past = {
            "id": "manual-past",
            "start": {"dateTime": "2026-11-16T09:00:00+01:00"},
            "end": {"dateTime": "2026-11-16T09:45:00+01:00"},
        }
        tagged_past = {
            "id": "tagged-past",
            "start": {"dateTime": "2026-11-16T10:00:00+01:00"},
            "end": {"dateTime": "2026-11-16T10:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        svc = _Service(existing_events=[manual_past, tagged_past])
        removed = gcal.prune_before(svc, "cal-id", datetime.fromisoformat("2026-11-24T00:00:00+01:00"))
        self.assertEqual(removed, 1)
        self.assertEqual([d["eventId"] for d in svc.events().deleted], ["tagged-past"])

    def test_prune_before_with_tagged_only_false_removes_manual_events(self):
        manual_past = {
            "id": "manual-past",
            "start": {"dateTime": "2026-11-16T09:00:00+01:00"},
            "end": {"dateTime": "2026-11-16T09:45:00+01:00"},
        }
        tagged_past = {
            "id": "tagged-past",
            "start": {"dateTime": "2026-11-16T10:00:00+01:00"},
            "end": {"dateTime": "2026-11-16T10:45:00+01:00"},
            "extendedProperties": {"private": {"source": "untis-sync"}},
        }
        svc = _Service(existing_events=[manual_past, tagged_past])
        removed = gcal.prune_before(
            svc,
            "cal-id",
            datetime.fromisoformat("2026-11-24T00:00:00+01:00"),
            tagged_only=False,
        )
        self.assertEqual(removed, 2)
        self.assertEqual([d["eventId"] for d in svc.events().deleted], ["manual-past", "tagged-past"])


if __name__ == "__main__":
    unittest.main()
