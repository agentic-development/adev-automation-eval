"""Unit tests for the CSV validator module."""

import os
import sys
import tempfile
import unittest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.validator import validate_csv


class TestValidator(unittest.TestCase):
    """Tests for validate_csv function."""

    def setUp(self):
        """Create a temp directory for test fixtures."""
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        """Clean up temp files."""
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_csv(self, filename, content):
        """Helper to write a CSV file in the temp directory."""
        path = os.path.join(self.tmpdir, filename)
        with open(path, "w") as f:
            f.write(content)
        return path

    def test_valid_expense_report(self):
        """Valid expense CSV with all required columns passes validation."""
        path = self._write_csv("expenses.csv", (
            "date,amount,category,employee,description,department\n"
            "01/15/2026,$245.00,office_supplies,Alice Johnson,Printer paper,Marketing\n"
            "2026-01-18,$1250.00,travel,Bob Smith,Flight to Chicago,Sales\n"
        ))
        result = validate_csv(path)
        self.assertTrue(result["valid"])
        self.assertEqual(result["file_type"], "expense_reports")
        self.assertEqual(result["errors"], [])

    def test_valid_timesheet(self):
        """Valid timesheet CSV with all required columns passes validation."""
        path = self._write_csv("timesheet.csv", (
            "date,hours,project,employee,notes\n"
            "03/01/2026,8.0,Website Redesign,Alice Johnson,Layout review\n"
            "2026-03-02,6.5,API Migration,Bob Smith,Refactoring\n"
        ))
        result = validate_csv(path)
        self.assertTrue(result["valid"])
        self.assertEqual(result["file_type"], "timesheets")
        self.assertEqual(result["errors"], [])

    def test_empty_file_fails(self):
        """Empty CSV file fails validation."""
        path = self._write_csv("empty.csv", "")
        result = validate_csv(path)
        self.assertFalse(result["valid"])
        self.assertTrue(len(result["errors"]) > 0)

    def test_missing_required_columns_expense(self):
        """CSV missing required expense columns fails validation."""
        path = self._write_csv("bad_expense.csv", (
            "date,amount,description\n"
            "01/15/2026,$245.00,Printer paper\n"
        ))
        result = validate_csv(path)
        self.assertFalse(result["valid"])
        self.assertTrue(any("category" in e.lower() or "employee" in e.lower()
                            for e in result["errors"]))

    def test_mismatched_column_count(self):
        """CSV with rows having different column counts fails validation."""
        path = self._write_csv("mismatch.csv", (
            "date,amount,category,employee,description,department\n"
            "01/15/2026,$245.00,office_supplies,Alice Johnson\n"
        ))
        result = validate_csv(path)
        self.assertFalse(result["valid"])
        self.assertTrue(any("column" in e.lower() for e in result["errors"]))

    def test_header_only_file(self):
        """CSV with header but no data rows passes validation."""
        path = self._write_csv("header_only.csv", (
            "date,amount,category,employee,description,department\n"
        ))
        result = validate_csv(path)
        self.assertTrue(result["valid"])

    def test_seed_data_expenses_q1(self):
        """Seed data file expenses_q1.csv passes validation."""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(project_root, "inbox", "expenses_q1.csv")
        if os.path.exists(path):
            result = validate_csv(path)
            self.assertTrue(result["valid"])
            self.assertEqual(result["file_type"], "expense_reports")

    def test_seed_data_timesheets(self):
        """Seed data file timesheets_march.csv passes validation."""
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(project_root, "inbox", "timesheets_march.csv")
        if os.path.exists(path):
            result = validate_csv(path)
            self.assertTrue(result["valid"])
            self.assertEqual(result["file_type"], "timesheets")


if __name__ == "__main__":
    unittest.main()
