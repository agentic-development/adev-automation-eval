"""Unit tests for the data transformer module."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.transformer import normalize_date, parse_currency, transform_rows


class TestNormalizeDate(unittest.TestCase):
    """Tests for date normalization to ISO 8601."""

    def test_mm_dd_yyyy(self):
        self.assertEqual(normalize_date("03/15/2026"), "2026-03-15")

    def test_already_iso(self):
        self.assertEqual(normalize_date("2026-03-15"), "2026-03-15")

    def test_dd_mon_yyyy(self):
        self.assertEqual(normalize_date("22-Jan-2026"), "2026-01-22")

    def test_dd_mon_yyyy_march(self):
        self.assertEqual(normalize_date("03-Mar-2026"), "2026-03-03")

    def test_dd_mon_yyyy_may(self):
        self.assertEqual(normalize_date("02-May-2026"), "2026-05-02")


class TestParseCurrency(unittest.TestCase):
    """Tests for currency string parsing."""

    def test_dollar_with_comma(self):
        self.assertAlmostEqual(parse_currency("$1,234.56"), 1234.56)

    def test_simple_dollar(self):
        self.assertAlmostEqual(parse_currency("$245.00"), 245.00)

    def test_large_amount(self):
        self.assertAlmostEqual(parse_currency("$2,100.00"), 2100.00)

    def test_plain_number(self):
        self.assertAlmostEqual(parse_currency("89.50"), 89.50)


class TestTransformRows(unittest.TestCase):
    """Tests for row transformation and categorization."""

    def test_categorize_valid_row(self):
        """Row with all required fields gets 'valid' category."""
        rows = [{"amount": "$245.00", "date": "01/15/2026",
                 "category": "office_supplies", "employee": "Alice",
                 "description": "Paper", "department": "Marketing"}]
        result = transform_rows(rows, "expense_reports")
        self.assertIn("valid", result[0]["categories"])

    def test_categorize_high_value(self):
        """Row with amount > $500 gets both valid and high_value categories."""
        rows = [{"amount": "$750.00", "date": "03/15/2026",
                 "category": "travel", "employee": "Bob",
                 "description": "Flight", "department": "Sales"}]
        result = transform_rows(rows, "expense_reports")
        self.assertIn("valid", result[0]["categories"])
        self.assertIn("high_value", result[0]["categories"])

    def test_categorize_flagged_missing_optional(self):
        """Row with missing optional field gets flagged category."""
        rows = [{"amount": "$310.50", "date": "02/22/2026",
                 "category": "office_supplies", "employee": "Grace",
                 "description": "", "department": "Design"}]
        result = transform_rows(rows, "expense_reports")
        self.assertIn("flagged", result[0]["categories"])

    def test_date_normalized(self):
        """Transformed row has ISO 8601 date."""
        rows = [{"amount": "$245.00", "date": "01/15/2026",
                 "category": "office_supplies", "employee": "Alice",
                 "description": "Paper", "department": "Marketing"}]
        result = transform_rows(rows, "expense_reports")
        self.assertEqual(result[0]["date"], "2026-01-15")

    def test_amount_parsed(self):
        """Transformed expense row has numeric amount."""
        rows = [{"amount": "$1,234.56", "date": "2026-01-18",
                 "category": "travel", "employee": "Bob",
                 "description": "Flight", "department": "Sales"}]
        result = transform_rows(rows, "expense_reports")
        self.assertAlmostEqual(result[0]["amount"], 1234.56)

    def test_whitespace_stripped(self):
        """Whitespace is stripped from string fields."""
        rows = [{"amount": "$245.00", "date": "01/15/2026",
                 "category": " office_supplies ", "employee": " Alice ",
                 "description": "Paper", "department": "Marketing"}]
        result = transform_rows(rows, "expense_reports")
        self.assertEqual(result[0]["category"], "office_supplies")
        self.assertEqual(result[0]["employee"], "Alice")

    def test_timesheet_transform(self):
        """Timesheet rows are transformed with valid category."""
        rows = [{"date": "03/01/2026", "hours": "8.0",
                 "project": "Website Redesign", "employee": "Alice",
                 "notes": "Layout review"}]
        result = transform_rows(rows, "timesheets")
        self.assertIn("valid", result[0]["categories"])
        self.assertEqual(result[0]["date"], "2026-03-01")

    def test_multi_category_row(self):
        """A single row can belong to multiple categories."""
        rows = [{"amount": "$750.00", "date": "03/15/2026",
                 "category": "travel", "employee": "Bob",
                 "description": "", "department": "Sales"}]
        result = transform_rows(rows, "expense_reports")
        categories = result[0]["categories"]
        self.assertIn("valid", categories)
        self.assertIn("high_value", categories)
        self.assertIn("flagged", categories)
        self.assertEqual(len(categories), 3)


if __name__ == "__main__":
    unittest.main()
