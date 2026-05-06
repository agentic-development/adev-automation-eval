"""Unit tests for the file archiver module."""

import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.archiver import archive_file


class TestArchiver(unittest.TestCase):
    """Tests for archive_file function."""

    def setUp(self):
        """Create a temp directory with a test file."""
        self.tmpdir = tempfile.mkdtemp()
        self.test_file = os.path.join(self.tmpdir, "test_data.csv")
        with open(self.test_file, "w") as f:
            f.write("date,amount\n01/01/2026,$100.00\n")
        self.archive_dir = os.path.join(self.tmpdir, "archive")

    def tearDown(self):
        """Clean up temp files."""
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_archive_creates_timestamped_copy(self):
        """Archived file has timestamp prefix in archive/ directory."""
        result = archive_file(self.test_file, self.archive_dir)
        self.assertTrue(os.path.exists(result))
        basename = os.path.basename(result)
        # Should match pattern: YYYYMMDD_HHMMSS_test_data.csv
        self.assertTrue(basename.endswith("_test_data.csv"))
        # Timestamp prefix should be 15 chars: YYYYMMDD_HHMMSS
        prefix = basename.split("_test_data.csv")[0]
        self.assertEqual(len(prefix), 15)  # YYYYMMDD_HHMMSS

    def test_archive_removes_original(self):
        """Original file is moved (not copied) to archive/."""
        archive_file(self.test_file, self.archive_dir)
        self.assertFalse(os.path.exists(self.test_file))

    def test_archive_creates_directory(self):
        """Archive directory is created if it does not exist."""
        self.assertFalse(os.path.exists(self.archive_dir))
        archive_file(self.test_file, self.archive_dir)
        self.assertTrue(os.path.isdir(self.archive_dir))

    def test_archive_preserves_content(self):
        """Archived file has the same content as the original."""
        with open(self.test_file) as f:
            original_content = f.read()
        result = archive_file(self.test_file, self.archive_dir)
        with open(result) as f:
            archived_content = f.read()
        self.assertEqual(original_content, archived_content)


if __name__ == "__main__":
    unittest.main()
