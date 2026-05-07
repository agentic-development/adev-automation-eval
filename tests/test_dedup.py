"""Unit tests for the duplicate detection module."""

import json
import os
import sys
import tempfile
import unittest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.dedup import (
    compute_hash,
    load_manifest,
    save_manifest,
    rebuild_manifest,
    check_duplicate,
    update_manifest,
)


class TestComputeHash(unittest.TestCase):
    """Tests for compute_hash function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_file(self, name, content):
        path = os.path.join(self.tmpdir, name)
        with open(path, "w") as f:
            f.write(content)
        return path

    def test_same_content_same_hash(self):
        """Two files with identical content produce the same hash."""
        p1 = self._write_file("a.csv", "date,amount\n2026-01-01,100\n")
        p2 = self._write_file("b.csv", "date,amount\n2026-01-01,100\n")
        self.assertEqual(compute_hash(p1), compute_hash(p2))

    def test_different_content_different_hash(self):
        """Two files with different content produce different hashes."""
        p1 = self._write_file("a.csv", "date,amount\n2026-01-01,100\n")
        p2 = self._write_file("b.csv", "date,amount\n2026-01-02,200\n")
        self.assertNotEqual(compute_hash(p1), compute_hash(p2))

    def test_empty_file_has_hash(self):
        """Empty file still produces a valid hash."""
        p = self._write_file("empty.csv", "")
        h = compute_hash(p)
        self.assertIsInstance(h, str)
        self.assertEqual(len(h), 64)  # SHA-256 hex digest length


class TestManifest(unittest.TestCase):
    """Tests for manifest load/save functions."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _manifest_path(self):
        return os.path.join(self.tmpdir, ".archive_hashes")

    def test_load_missing_manifest_returns_empty(self):
        """Loading a missing manifest returns empty dict."""
        result = load_manifest(os.path.join(self.tmpdir, "nonexistent"))
        self.assertEqual(result, {})

    def test_save_and_load_roundtrip(self):
        """Saved manifest can be loaded back."""
        path = self._manifest_path()
        data = {"abc123": ["file1.csv"]}
        save_manifest(data, path)
        loaded = load_manifest(path)
        self.assertEqual(loaded, data)

    def test_corrupted_manifest_returns_empty(self):
        """Corrupted manifest returns empty dict."""
        path = self._manifest_path()
        with open(path, "w") as f:
            f.write("{bad json")
        result = load_manifest(path)
        self.assertEqual(result, {})


class TestRebuildManifest(unittest.TestCase):
    """Tests for rebuild_manifest function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.archive_dir = os.path.join(self.tmpdir, "archive")
        os.makedirs(self.archive_dir)
        self.manifest_path = os.path.join(self.tmpdir, ".archive_hashes")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_rebuild_from_archive(self):
        """Manifest is rebuilt from archive directory contents."""
        # Write a CSV to the archive
        csv_path = os.path.join(self.archive_dir, "20260101_120000_test.csv")
        with open(csv_path, "w") as f:
            f.write("date,amount\n2026-01-01,100\n")

        manifest = rebuild_manifest(self.archive_dir, self.manifest_path)
        self.assertTrue(len(manifest) > 0)
        # Manifest should contain the hash of the file
        file_hash = compute_hash(csv_path)
        self.assertIn(file_hash, manifest)

    def test_rebuild_empty_archive(self):
        """Rebuilding from empty archive returns empty manifest."""
        manifest = rebuild_manifest(self.archive_dir, self.manifest_path)
        self.assertEqual(manifest, {})

    def test_rebuild_nonexistent_archive(self):
        """Rebuilding from nonexistent archive returns empty manifest."""
        manifest = rebuild_manifest("/tmp/nonexistent_dir_12345", self.manifest_path)
        self.assertEqual(manifest, {})


class TestCheckDuplicate(unittest.TestCase):
    """Tests for check_duplicate function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_file(self, name, content):
        path = os.path.join(self.tmpdir, name)
        with open(path, "w") as f:
            f.write(content)
        return path

    def test_not_duplicate_in_empty_manifest(self):
        """File is not a duplicate when manifest is empty."""
        p = self._write_file("new.csv", "data\n")
        is_dup, h = check_duplicate(p, {})
        self.assertFalse(is_dup)

    def test_duplicate_found_in_manifest(self):
        """File is detected as duplicate when hash is in manifest."""
        p = self._write_file("dup.csv", "data\n")
        h = compute_hash(p)
        manifest = {h: ["old_data.csv"]}
        is_dup, returned_hash = check_duplicate(p, manifest)
        self.assertTrue(is_dup)
        self.assertEqual(returned_hash, h)

    def test_different_content_not_duplicate(self):
        """File with different content is not a duplicate."""
        p = self._write_file("unique.csv", "unique data\n")
        manifest = {"other_hash": ["old.csv"]}
        is_dup, _ = check_duplicate(p, manifest)
        self.assertFalse(is_dup)


class TestUpdateManifest(unittest.TestCase):
    """Tests for update_manifest function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def test_adds_new_hash(self):
        """New hash is added to manifest."""
        manifest = {}
        manifest_path = os.path.join(self.tmpdir, ".archive_hashes")
        update_manifest("test.csv", "abc123", manifest, manifest_path)
        self.assertIn("abc123", manifest)
        self.assertIn("test.csv", manifest["abc123"])

    def test_appends_to_existing_hash(self):
        """Second file with same hash is appended."""
        manifest = {"abc123": ["first.csv"]}
        manifest_path = os.path.join(self.tmpdir, ".archive_hashes")
        update_manifest("second.csv", "abc123", manifest, manifest_path)
        self.assertEqual(len(manifest["abc123"]), 2)
        self.assertIn("second.csv", manifest["abc123"])


if __name__ == "__main__":
    unittest.main()
