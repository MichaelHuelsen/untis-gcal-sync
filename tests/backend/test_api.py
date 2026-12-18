import tempfile
import time
import unittest
from datetime import datetime
from pathlib import Path
from unittest import mock

from fastapi.testclient import TestClient

from backend.app.api import routes_sync
from backend.app.main import app
from backend.app.services import config_service as cs
from backend.app.storage.run_store import RunStore
from untis import Lesson

KID = {"name": "Anna", "server": "x.webuntis.com", "school": "s", "username": "u",
       "password": "hunter2", "student": "self"}
BODY = {"timezone": "Europe/Berlin", "labels": {"calendarPrefix": "T", "cancelledSuffix": " (x)",
        "teacherLabel": "Teacher", "unknownSubject": "Lesson"}, "kids": [KID]}
LESSON = Lesson(datetime(2026, 11, 23, 8), datetime(2026, 11, 23, 8, 45), "Math", "", "101", False)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.stack = [
            mock.patch.object(cs, "CONFIG", Path(self.tmp.name) / "config.toml"),
            mock.patch.object(routes_sync, "store", RunStore(history_dir=None)),
        ]
        for p in self.stack:
            p.start()
        self.c = TestClient(app)

    def tearDown(self):
        for p in self.stack:
            p.stop()
        self.tmp.cleanup()

    def save(self):
        r = self.c.put("/api/config", json=BODY)
        self.assertTrue(r.json()["saved"], r.text)

    def test_config_never_leaks_password(self):
        self.save()
        for r in (self.c.get("/api/config"), self.c.put("/api/config", json=BODY)):
            self.assertNotIn("hunter2", r.text)
        kid = self.c.get("/api/config").json()["kids"][0]
        self.assertTrue(kid["hasPassword"])

    def test_blank_password_on_put_keeps_stored(self):
        self.save()
        body = {**BODY, "kids": [{**KID, "password": ""}]}
        self.assertTrue(self.c.put("/api/config", json=body).json()["saved"])
        self.assertEqual(cs.load_config()["kids"][0]["password"], "hunter2")

    def test_invalid_config_returns_diagnostics_and_does_not_save(self):
        body = {**BODY, "kids": [{**KID, "server": "https://x"}]}
        r = self.c.put("/api/config", json=body).json()
        self.assertFalse(r["saved"])
        self.assertEqual(r["diagnostics"][0]["field"], "kids[0].server")
        self.assertFalse(cs.CONFIG.exists())

    def test_unknown_field_rejected(self):
        self.assertEqual(self.c.put("/api/config", json={**BODY, "evil": 1}).status_code, 422)

    def test_prune_all_requires_confirmation(self):
        self.save()
        self.assertEqual(self.c.post("/api/sync/run", json={"pruneAll": True}).status_code, 422)

    def test_dry_run_returns_lessons(self):
        self.save()
        with mock.patch("untis.fetch_week", return_value=[LESSON]):
            r = self.c.post("/api/sync/dry-run", json={"week": 0}).json()
        self.assertEqual(r["kids"][0]["lessons"][0]["subject"], "Math")

    def test_run_lifecycle_and_sse(self):
        self.save()
        with mock.patch("gcal.token_status", return_value="valid"), \
             mock.patch("untis.fetch_week", return_value=[LESSON]), \
             mock.patch("gcal.service", return_value=object()), \
             mock.patch("gcal.get_or_create_calendar", return_value=("c", False)), \
             mock.patch("gcal.replace_week", return_value={"deleted": 0, "inserted": 1}), \
             mock.patch("gcal.prune_duplicates", return_value=0), \
             mock.patch("gcal.prune_before", return_value=0):
            r = self.c.post("/api/sync/run", json={"week": 0})
            self.assertEqual(r.status_code, 202)
            run_id = r.json()["runId"]
            for _ in range(50):
                run = self.c.get(f"/api/sync/runs/{run_id}").json()
                if run["status"] != "running":
                    break
                time.sleep(0.05)
        self.assertEqual(run["status"], "ok")
        self.assertEqual(run["summary"]["kids"][0]["inserted"], 1)
        stream = self.c.get(f"/api/sync/stream/{run_id}").text
        for step in ("run_started", "kid_fetch_done", "kid_sync_done", "cleanup_done", "run_finished", "event: end"):
            self.assertIn(step, stream)
        self.assertNotIn("hunter2", stream)
        self.assertEqual(self.c.get("/api/sync/runs").json()[0]["runId"], run_id)

    def test_run_requires_google_auth(self):
        self.save()
        with mock.patch("gcal.token_status", return_value="missing"):
            self.assertEqual(self.c.post("/api/sync/run", json={}).status_code, 409)

    def test_weeks_out_of_range_rejected(self):
        self.save()
        for n in (0, 9):
            self.assertEqual(self.c.post("/api/sync/dry-run", json={"week": 0, "weeks": n}).status_code, 422)

    def test_unknown_run_404(self):
        self.assertEqual(self.c.get("/api/sync/runs/nope").status_code, 404)
        self.assertEqual(self.c.get("/api/sync/stream/nope").status_code, 404)

    def test_foreign_host_and_cross_origin_refused(self):
        self.assertEqual(self.c.get("/api/health", headers={"host": "evil.example"}).status_code, 400)
        r = self.c.put("/api/config", json=BODY, headers={"origin": "http://evil.example"})
        self.assertEqual(r.status_code, 403)


if __name__ == "__main__":
    unittest.main()
