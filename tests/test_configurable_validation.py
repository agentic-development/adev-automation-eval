"""Unit tests for configurable validation rules."""

import os
import sys
import tempfile
import unittest

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.validator import validate_csv, load_validation_rules, DEFAULT_SCHEMAS


class TestLoadValidationRules(unittest.TestCase):
    """Tests for load_validation_rules function."""

    def test_no_config_returns_defaults(self):
        """Empty config returns default schemas."""
        rules = load_validation_rules({})
        self.assertEqual(rules["schemas"], dict(DEFAULT_SCHEMAS))
        self.assertIsNone(rules["max_rows"])
        self.assertIsNone(rules["require_headers"])

    def test_no_validation_rules_key(self):
        """Config without validation_rules key returns defaults."""
        rules = load_validation_rules({"email": {}})
        self.assertEqual(rules["schemas"], dict(DEFAULT_SCHEMAS))

    def test_custom_schema_overrides_builtin(self):
        """Custom schema overrides built-in for the same file type."""
        config = {"validation_rules": {
            "schemas": {
                "expense_reports": ["amount", "date", "vendor"],
            }
        }}
        rules = load_validation_rules(config)
        self.assertEqual(rules["schemas"]["expense_reports"], {"amount", "date", "vendor"})
        # timesheets should still be default
        self.assertEqual(rules["schemas"]["timesheets"], DEFAULT_SCHEMAS["timesheets"])

    def test_new_file_type_added(self):
        """Custom schema can define a new file type."""
        config = {"validation_rules": {
            "schemas": {
                "invoices": ["invoice_id", "amount", "vendor"],
            }
        }}
        rules = load_validation_rules(config)
        self.assertIn("invoices", rules["schemas"])
        self.assertEqual(rules["schemas"]["invoices"], {"invoice_id", "amount", "vendor"})

    def test_max_rows_parsed(self):
        """max_rows is parsed from config."""
        config = {"validation_rules": {"max_rows": 100}}
        rules = load_validation_rules(config)
        self.assertEqual(rules["max_rows"], 100)

    def test_max_rows_invalid_ignored(self):
        """Invalid max_rows value is ignored."""
        config = {"validation_rules": {"max_rows": "not a number"}}
        rules = load_validation_rules(config)
        self.assertIsNone(rules["max_rows"])

    def test_require_headers_parsed(self):
        """require_headers list is parsed from config."""
        config = {"validation_rules": {"require_headers": ["id", "date"]}}
        rules = load_validation_rules(config)
        self.assertEqual(rules["require_headers"], ["id", "date"])

    def test_require_headers_non_list_ignored(self):
        """Non-list require_headers is ignored."""
        config = {"validation_rules": {"require_headers": "id"}}
        rules = load_validation_rules(config)
        self.assertIsNone(rules["require_headers"])

    def test_malformed_validation_rules_returns_defaults(self):
        """Non-dict validation_rules returns defaults."""
        config = {"validation_rules": "bad"}
        rules = load_validation_rules(config)
        self.assertEqual(rules["schemas"], dict(DEFAULT_SCHEMAS))


class TestValidateWithCustomRules(unittest.TestCase):
    """Tests for validate_csv with custom validation rules."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_csv(self, filename, content):
        path = os.path.join(self.tmpdir, filename)
        with open(path, "w") as f:
            f.write(content)
        return path

    def test_custom_file_type_detected(self):
        """CSV matching a custom schema is detected as that file type."""
        rules = load_validation_rules({"validation_rules": {
            "schemas": {"invoices": ["invoice_id", "amount", "vendor"]}
        }})
        path = self._write_csv("inv.csv", (
            "invoice_id,amount,vendor,notes\n"
            "INV-001,$500.00,Acme Corp,Test\n"
        ))
        result = validate_csv(path, validation_rules=rules)
        self.assertTrue(result["valid"])
        self.assertEqual(result["file_type"], "invoices")

    def test_max_rows_exceeded(self):
        """File exceeding max_rows fails validation."""
        rules = load_validation_rules({"validation_rules": {"max_rows": 2}})
        path = self._write_csv("big.csv", (
            "date,amount,category,employee\n"
            "2026-01-01,$100,office,Alice\n"
            "2026-01-02,$200,travel,Bob\n"
            "2026-01-03,$300,food,Carol\n"
        ))
        result = validate_csv(path, validation_rules=rules)
        self.assertFalse(result["valid"])
        self.assertTrue(any("max_rows" in e for e in result["errors"]))

    def test_max_rows_not_exceeded(self):
        """File within max_rows passes."""
        rules = load_validation_rules({"validation_rules": {"max_rows": 5}})
        path = self._write_csv("small.csv", (
            "date,amount,category,employee\n"
            "2026-01-01,$100,office,Alice\n"
        ))
        result = validate_csv(path, validation_rules=rules)
        self.assertTrue(result["valid"])

    def test_require_headers_present(self):
        """File with all required headers passes."""
        rules = load_validation_rules({"validation_rules": {
            "require_headers": ["date", "employee"]
        }})
        path = self._write_csv("ok.csv", (
            "date,amount,category,employee\n"
            "2026-01-01,$100,office,Alice\n"
        ))
        result = validate_csv(path, validation_rules=rules)
        self.assertTrue(result["valid"])

    def test_require_headers_missing(self):
        """File missing a required header fails validation."""
        rules = load_validation_rules({"validation_rules": {
            "require_headers": ["date", "tracking_id"]
        }})
        path = self._write_csv("missing.csv", (
            "date,amount,category,employee\n"
            "2026-01-01,$100,office,Alice\n"
        ))
        result = validate_csv(path, validation_rules=rules)
        self.assertFalse(result["valid"])
        self.assertTrue(any("tracking_id" in e for e in result["errors"]))

    def test_no_rules_backward_compatible(self):
        """validate_csv without rules uses defaults (backward compatible)."""
        path = self._write_csv("expenses.csv", (
            "date,amount,category,employee\n"
            "2026-01-01,$100,office,Alice\n"
        ))
        result = validate_csv(path)
        self.assertTrue(result["valid"])
        self.assertEqual(result["file_type"], "expense_reports")


if __name__ == "__main__":
    unittest.main()
