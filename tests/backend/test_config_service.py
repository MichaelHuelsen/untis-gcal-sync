import tempfile
import unittest
from pathlib import Path

from backend.app.services import config_service as cs


def _cfg(**kid):
    return {
        "timezone": "Europe/Berlin",
        "labels": dict(cs.DEFAULT_LABELS),
        "kids": [{"name": "Anna", "server": "x.webuntis.com", "school": "s", "username": "u",
                  "password": "pw", "student": "self", **kid}],
    }


class ConfigTests(unittest.TestCase):
    def test_roundtrip_preserves_unicode_and_format(self):
        cfg = _cfg(name="Zoë")
        cfg["labels"]["cancelled_suffix"] = " (entfällt)"
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "config.toml"
            cs.save_config(cfg, p)
            self.assertEqual(cs.load_config(p), cfg)
            self.assertEqual(p.stat().st_mode & 0o777, 0o600)

    def test_masked_hides_password(self):
        out = cs.masked(_cfg())
        self.assertNotIn("password", out["kids"][0])
        self.assertTrue(out["kids"][0]["has_password"])

    def test_blank_password_keeps_stored_one(self):
        merged = cs.merge_passwords(_cfg(password=""), _cfg(password="old"))
        self.assertEqual(merged["kids"][0]["password"], "old")

    def test_validation(self):
        fields = {d["field"] for d in cs.validate(_cfg(server="https://x/y", student="abc", password=""))}
        self.assertEqual(fields, {"kids[0].server", "kids[0].student", "kids[0].password"})
        self.assertEqual(cs.validate(_cfg()), [])

    def test_duplicate_names_and_bad_timezone(self):
        cfg = _cfg()
        cfg["kids"].append(dict(cfg["kids"][0], name="anna"))
        cfg["timezone"] = "Mars/Base"
        fields = {d["field"] for d in cs.validate(cfg)}
        self.assertEqual(fields, {"timezone", "kids[1].name"})


if __name__ == "__main__":
    unittest.main()
