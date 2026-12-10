import json
import tempfile
import unittest
from pathlib import Path

from feed import write_feed


class FeedTests(unittest.TestCase):
    def test_only_writes_when_data_changes(self):
        for key in ("events", "g"):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "data" / "feed.json"
                data = {key: [["first"]], "source": "https://example.com"}
                self.assertTrue(write_feed(output, data, "2026-01-01T00:00:00+00:00"))
                original = output.read_bytes()
                self.assertFalse(write_feed(output, data, "2026-01-02T00:00:00+00:00"))
                self.assertEqual(output.read_bytes(), original)
                self.assertTrue(write_feed(output, {**data, key: [["second"]]}, "2026-01-02T00:00:00+00:00"))
                self.assertEqual(json.loads(output.read_text())["updatedAt"], "2026-01-02T00:00:00+00:00")

    def test_repairs_missing_or_invalid_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "feed.json"
            for timestamp in (None, "invalid", "2026-01-01"):
                output.write_text(json.dumps({"g": [], "updatedAt": timestamp}))
                self.assertTrue(write_feed(output, {"g": []}, "2026-01-02T00:00:00+00:00"))

    def test_invalid_existing_feed_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "feed.json"
            output.write_text("invalid")
            with self.assertRaises(json.JSONDecodeError):
                write_feed(output, {"g": []}, "timestamp")
            self.assertEqual(output.read_text(), "invalid")


if __name__ == "__main__":
    unittest.main()
