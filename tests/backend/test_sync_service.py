import unittest
from datetime import date, datetime
from unittest import mock

from backend.app.models.domain import SyncOptions
from backend.app.services import config_service as cs
from backend.app.services.sync_service import run_sync
from untis import Lesson

CFG = {
    "timezone": "Europe/Berlin",
    "labels": dict(cs.DEFAULT_LABELS),
    "kids": [
        {"name": "Anna", "server": "s", "school": "x", "username": "u", "password": "hunter2", "student": "self"},
        {"name": "Ben", "server": "s", "school": "x", "username": "u", "password": "p4ss", "student": "self"},
    ],
}
LESSON = Lesson(datetime(2026, 11, 23, 8), datetime(2026, 11, 23, 8, 45), "Math", "", "101", False)
SUNDAY = date(2026, 11, 22)


class SyncServiceTests(unittest.TestCase):
    def run_it(self, opts, fetch=None, **patches):
        events = []
        emit = lambda step, message, **kw: events.append((step, kw.get("kid"), message, kw.get("counters")))
        with mock.patch("untis.fetch_week", side_effect=fetch or (lambda *a, **k: [LESSON])), \
             mock.patch("gcal.service", return_value=object()) as svc, \
             mock.patch("gcal.get_or_create_calendar", return_value=("cal", True)) as goc, \
             mock.patch("gcal.replace_week", return_value={"deleted": 2, "inserted": 1}) as rw, \
             mock.patch("gcal.prune_duplicates", return_value=3) as pd, \
             mock.patch("gcal.prune_before", return_value=4) as pb:
            res = run_sync(CFG, opts, emit, SUNDAY)
        return res, events, dict(svc=svc, goc=goc, rw=rw, pd=pd, pb=pb)

    def test_dry_run_never_touches_google(self):
        res, events, m = self.run_it(SyncOptions(dry_run=True))
        m["svc"].assert_not_called()
        self.assertEqual(res.status, "ok")
        self.assertEqual(res.week_start, "2026-11-23")  # Sunday -> upcoming week
        self.assertEqual(res.kids[0].lessons[0]["subject"], "Math")

    def test_multiple_weeks_span_one_window(self):
        res, _, m = self.run_it(SyncOptions(week=1, weeks=3))
        self.assertEqual((res.week_start, res.week_end), ("2026-11-23", "2026-12-11"))  # Mon .. Fri of 3rd week
        window_start, window_end = m["rw"].call_args.args[3:5]
        self.assertEqual((window_start.date().isoformat(), window_end.date().isoformat()), ("2026-11-23", "2026-12-12"))

    def test_real_run_stats_and_event_order(self):
        res, events, m = self.run_it(SyncOptions(week=0))
        self.assertEqual(res.week_start, "2026-11-16")
        self.assertEqual([(k.deleted, k.inserted, k.duplicates_pruned, k.past_pruned) for k in res.kids],
                         [(2, 1, 3, 4)] * 2)
        self.assertEqual([e[0] for e in events],
                         ["run_started"] + ["kid_fetch_done", "kid_sync_done", "cleanup_done"] * 2 + ["run_finished"])
        m["svc"].assert_called_once()  # service shared across kids

    def test_keep_past_skips_cleanup_and_prune_all_widens_scope(self):
        _, _, m = self.run_it(SyncOptions(keep_past=True))
        m["pd"].assert_not_called()
        _, _, m = self.run_it(SyncOptions(prune_all=True))
        self.assertFalse(m["pd"].call_args.kwargs["tagged_only"])
        _, _, m = self.run_it(SyncOptions())
        self.assertTrue(m["pb"].call_args.kwargs["tagged_only"])

    def test_failing_kid_does_not_stop_others_and_error_is_scrubbed(self):
        def fetch(kid, *a, **k):
            if kid["name"] == "Anna":
                raise RuntimeError("login failed for password hunter2")
            return [LESSON]

        res, events, _ = self.run_it(SyncOptions(), fetch=fetch)
        self.assertEqual(res.status, "failed")
        self.assertEqual([k.status for k in res.kids], ["failed", "ok"])
        self.assertNotIn("hunter2", res.kids[0].error)
        self.assertNotIn("hunter2", str(events))
        self.assertIn("run_failed", [e[0] for e in events])


if __name__ == "__main__":
    unittest.main()
