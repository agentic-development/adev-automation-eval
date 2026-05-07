"""Unit tests for the scheduled watching mode module."""

import os
import signal
import sys
import tempfile
import threading
import time
import unittest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.watcher import Watcher, parse_interval, MIN_INTERVAL, DEFAULT_INTERVAL


class TestParseInterval(unittest.TestCase):
    """Tests for parse_interval function."""

    def test_valid_integer(self):
        """Valid integer string is parsed correctly."""
        self.assertEqual(parse_interval("60"), 60)

    def test_below_minimum_clamped(self):
        """Value below minimum is clamped to MIN_INTERVAL."""
        self.assertEqual(parse_interval("2"), MIN_INTERVAL)

    def test_zero_clamped(self):
        """Zero is clamped to MIN_INTERVAL."""
        self.assertEqual(parse_interval("0"), MIN_INTERVAL)

    def test_negative_clamped(self):
        """Negative value is clamped to MIN_INTERVAL."""
        self.assertEqual(parse_interval("-10"), MIN_INTERVAL)

    def test_non_numeric_raises(self):
        """Non-numeric string raises ValueError."""
        with self.assertRaises(ValueError):
            parse_interval("abc")

    def test_none_raises(self):
        """None raises ValueError."""
        with self.assertRaises(ValueError):
            parse_interval(None)

    def test_exact_minimum(self):
        """Exact minimum value is accepted."""
        self.assertEqual(parse_interval(str(MIN_INTERVAL)), MIN_INTERVAL)


class TestWatcherInit(unittest.TestCase):
    """Tests for Watcher initialization."""

    def test_default_interval(self):
        """Default interval is DEFAULT_INTERVAL."""
        w = Watcher()
        self.assertEqual(w.interval, DEFAULT_INTERVAL)

    def test_custom_interval(self):
        """Custom interval is set correctly."""
        w = Watcher(interval=60)
        self.assertEqual(w.interval, 60)

    def test_interval_clamped_to_minimum(self):
        """Interval below minimum is clamped."""
        w = Watcher(interval=1)
        self.assertEqual(w.interval, MIN_INTERVAL)

    def test_initial_counts_zero(self):
        """Initial processing counts are zero."""
        w = Watcher()
        self.assertEqual(w.total_processed, 0)
        self.assertEqual(w.total_failed, 0)
        self.assertEqual(w.total_duplicates, 0)


class TestWatcherHasCsvFiles(unittest.TestCase):
    """Tests for Watcher._has_csv_files method."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_no_csv_files(self):
        """Returns False when inbox has no CSV files."""
        w = Watcher(inbox=self.tmpdir)
        self.assertFalse(w._has_csv_files())

    def test_has_csv_files(self):
        """Returns True when inbox has CSV files."""
        csv_path = os.path.join(self.tmpdir, "test.csv")
        with open(csv_path, "w") as f:
            f.write("header\ndata\n")
        w = Watcher(inbox=self.tmpdir)
        self.assertTrue(w._has_csv_files())

    def test_nonexistent_inbox(self):
        """Returns False when inbox does not exist."""
        w = Watcher(inbox="/tmp/nonexistent_inbox_12345")
        self.assertFalse(w._has_csv_files())


class TestWatcherRun(unittest.TestCase):
    """Tests for Watcher.run method with signal-based shutdown."""

    def test_graceful_shutdown(self):
        """Watcher shuts down gracefully when running is set to False."""
        call_count = 0

        def mock_process():
            nonlocal call_count
            call_count += 1
            return {"processed": 1, "failed": 0, "duplicates": 0}

        tmpdir = tempfile.mkdtemp()
        csv_path = os.path.join(tmpdir, "test.csv")
        with open(csv_path, "w") as f:
            f.write("header\ndata\n")

        w = Watcher(inbox=tmpdir, interval=MIN_INTERVAL, process_fn=mock_process)

        def stop_after_delay():
            time.sleep(0.3)
            w.running = False

        stopper = threading.Thread(target=stop_after_delay)
        stopper.start()
        w.run()
        stopper.join()

        self.assertEqual(w.total_processed, call_count)

        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)

    def test_accumulates_counts(self):
        """Watcher accumulates processed/failed counts across cycles."""
        cycle = 0

        def mock_process():
            nonlocal cycle
            cycle += 1
            if cycle <= 2:
                return {"processed": 2, "failed": 1, "duplicates": 0}
            return {"processed": 0, "failed": 0, "duplicates": 0}

        tmpdir = tempfile.mkdtemp()
        csv_path = os.path.join(tmpdir, "test.csv")

        w = Watcher(inbox=tmpdir, interval=MIN_INTERVAL, process_fn=mock_process)

        def stop_and_recreate():
            # Let it run two cycles, recreating the file each time
            for _ in range(2):
                with open(csv_path, "w") as f:
                    f.write("header\ndata\n")
                time.sleep(0.2)
            w.running = False

        stopper = threading.Thread(target=stop_and_recreate)
        stopper.start()
        w.run()
        stopper.join()

        # Should have processed at least some files
        self.assertGreaterEqual(w.total_processed, 2)

        import shutil
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
