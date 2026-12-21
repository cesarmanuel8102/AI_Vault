import hashlib
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from bil import URL, load_yield, parse_issuer


class IssuerYieldTests(unittest.TestCase):
    def setUp(self):
        private = tempfile.TemporaryDirectory()
        self.addCleanup(private.cleanup)
        self.root = Path(private.name)
        folder = self.root / "bil"
        folder.mkdir()
        self.body = b'<div id="yields">Yields as of Dec 17 2026<table><tr><td>30 Day SEC Yield</td><td>3.98%</td></tr><tr><td>30 Day SEC Yield (Unsubsidized)</td><td>8.88%</td></tr></table></div>'
        self.raw = folder / 'record.html'
        self.raw.write_bytes(self.body)
        entry = dict(as_of="2026-12-17", annual_rate=0.0398, captured_utc="2026-12-20T23:00:00+00:00",
                     source=URL, sha256=hashlib.sha256(self.body).hexdigest())
        (folder / 'record.json').write_text(json.dumps(entry), encoding='utf-8')

    def test_archive_point_in_time_and_expiry(self):
        self.assertIsNone(load_yield(self.root, datetime(2026, 12, 18, 16, tzinfo=timezone.utc)))
        valid = load_yield(self.root, datetime(2026, 12, 21, 16, tzinfo=timezone.utc))
        self.assertEqual(valid['annual_rate'], 0.0398)
        self.assertTrue(valid['stale_yield'])
        self.assertIsNone(load_yield(self.root, datetime(2026, 12, 29, 16, tzinfo=timezone.utc)))

    def test_modified_source_and_ambiguous_rate_fail(self):
        self.raw.write_bytes(self.body + b' ')
        with self.assertRaises(ValueError):
            load_yield(self.root, datetime(2026, 12, 21, 16, tzinfo=timezone.utc))
        with self.assertRaises(ValueError):
            parse_issuer(self.body.replace(b' (Unsubsidized)', b''))


if __name__ == "__main__":
    unittest.main()
