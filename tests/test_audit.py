"""Unit tests for the audit trail module."""

import json
import os
import sys
import tempfile
import unittest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.audit import log_event, read_audit_log, _ensure_audit_dir


class TestEnsureAuditDir(unittest.TestCase):
    """Tests for _ensure_audit_dir function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_creates_directory(self):
        """Audit directory is created if it does not exist."""
        audit_dir = os.path.join(self.tmpdir, "audit")
        result = _ensure_audit_dir(audit_dir)
        self.assertIsNotNone(result)
        self.assertTrue(os.path.isdir(audit_dir))

    def test_existing_directory_ok(self):
        """Existing directory is accepted without error."""
        audit_dir = os.path.join(self.tmpdir, "audit")
        os.makedirs(audit_dir)
        result = _ensure_audit_dir(audit_dir)
        self.assertIsNotNone(result)


class TestLogEvent(unittest.TestCase):
    """Tests for log_event function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.audit_dir = os.path.join(self.tmpdir, "audit")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_creates_audit_file(self):
        """Audit log file is created on first event."""
        result = log_event("test_event", {"key": "value"},
                          audit_dir=self.audit_dir)
        self.assertTrue(result)
        self.assertTrue(os.path.exists(os.path.join(self.audit_dir, "audit.log")))

    def test_record_is_valid_json(self):
        """Each audit record is valid JSON."""
        log_event("processed", {"filename": "test.csv"},
                 audit_dir=self.audit_dir)
        log_path = os.path.join(self.audit_dir, "audit.log")
        with open(log_path) as f:
            line = f.readline().strip()
        record = json.loads(line)
        self.assertEqual(record["event"], "processed")
        self.assertIn("timestamp", record)
        self.assertEqual(record["details"]["filename"], "test.csv")

    def test_appends_multiple_records(self):
        """Multiple events are appended to the same file."""
        log_event("run_start", {"files_found": 3}, audit_dir=self.audit_dir)
        log_event("processed", {"filename": "a.csv"}, audit_dir=self.audit_dir)
        log_event("failed", {"filename": "b.csv"}, audit_dir=self.audit_dir)
        log_event("run_end", {"processed": 1, "failed": 1}, audit_dir=self.audit_dir)

        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertEqual(len(records), 4)
        self.assertEqual(records[0]["event"], "run_start")
        self.assertEqual(records[1]["event"], "processed")
        self.assertEqual(records[2]["event"], "failed")
        self.assertEqual(records[3]["event"], "run_end")

    def test_event_without_details(self):
        """Event without details omits the details key."""
        log_event("heartbeat", audit_dir=self.audit_dir)
        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["event"], "heartbeat")
        self.assertNotIn("details", records[0])

    def test_record_has_timestamp(self):
        """Each record includes an ISO format timestamp."""
        log_event("test", audit_dir=self.audit_dir)
        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertIn("timestamp", records[0])
        # Should be parseable as ISO datetime
        from datetime import datetime
        datetime.fromisoformat(records[0]["timestamp"])


class TestReadAuditLog(unittest.TestCase):
    """Tests for read_audit_log function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.audit_dir = os.path.join(self.tmpdir, "audit")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_missing_file_returns_empty(self):
        """Missing audit log returns empty list."""
        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertEqual(records, [])

    def test_corrupted_lines_skipped(self):
        """Corrupted lines in the log are skipped."""
        os.makedirs(self.audit_dir)
        log_path = os.path.join(self.audit_dir, "audit.log")
        with open(log_path, "w") as f:
            f.write('{"event": "good", "timestamp": "2026-01-01T00:00:00"}\n')
            f.write("not json\n")
            f.write('{"event": "also_good", "timestamp": "2026-01-01T00:01:00"}\n')

        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertEqual(len(records), 2)
        self.assertEqual(records[0]["event"], "good")
        self.assertEqual(records[1]["event"], "also_good")

    def test_empty_file_returns_empty(self):
        """Empty audit log file returns empty list."""
        os.makedirs(self.audit_dir)
        log_path = os.path.join(self.audit_dir, "audit.log")
        with open(log_path, "w") as f:
            f.write("")
        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertEqual(records, [])


class TestAuditEventTypes(unittest.TestCase):
    """Tests verifying all expected event types can be logged."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.audit_dir = os.path.join(self.tmpdir, "audit")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_all_event_types(self):
        """All pipeline event types can be logged and read back."""
        events = [
            ("run_start", {"files_found": 5}),
            ("processed", {"filename": "a.csv", "file_type": "expense_reports", "rows": 10}),
            ("failed", {"filename": "b.csv", "reason": "Missing columns"}),
            ("duplicate", {"filename": "c.csv", "hash": "abc123"}),
            ("run_end", {"processed": 1, "failed": 1, "duplicates": 1}),
        ]
        for event_type, details in events:
            log_event(event_type, details, audit_dir=self.audit_dir)

        records = read_audit_log(audit_dir=self.audit_dir)
        self.assertEqual(len(records), 5)
        for i, (expected_type, expected_details) in enumerate(events):
            self.assertEqual(records[i]["event"], expected_type)
            self.assertEqual(records[i]["details"], expected_details)


if __name__ == "__main__":
    unittest.main()
