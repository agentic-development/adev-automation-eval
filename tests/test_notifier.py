"""Unit tests for the email notification module."""

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

# Ensure the project root is on sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from processor.notifier import load_config, send_error_notification, _validate_email_config


class TestLoadConfig(unittest.TestCase):
    """Tests for load_config function."""

    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()

    def tearDown(self):
        import shutil
        shutil.rmtree(self.tmpdir, ignore_errors=True)

    def _write_config(self, data):
        path = os.path.join(self.tmpdir, "config.json")
        with open(path, "w") as f:
            json.dump(data, f)
        return path

    def test_missing_config_returns_empty_dict(self):
        """Missing config.json returns empty dict without error."""
        result = load_config(os.path.join(self.tmpdir, "nonexistent.json"))
        self.assertEqual(result, {})

    def test_valid_config_loaded(self):
        """Valid config.json is loaded correctly."""
        path = self._write_config({"email": {"smtp_host": "mail.example.com"}})
        result = load_config(path)
        self.assertIn("email", result)
        self.assertEqual(result["email"]["smtp_host"], "mail.example.com")

    def test_malformed_json_returns_empty_dict(self):
        """Malformed JSON returns empty dict with warning."""
        path = os.path.join(self.tmpdir, "config.json")
        with open(path, "w") as f:
            f.write("{not valid json")
        result = load_config(path)
        self.assertEqual(result, {})

    def test_empty_file_returns_empty_dict(self):
        """Empty config file returns empty dict."""
        path = os.path.join(self.tmpdir, "config.json")
        with open(path, "w") as f:
            f.write("")
        result = load_config(path)
        self.assertEqual(result, {})


class TestValidateEmailConfig(unittest.TestCase):
    """Tests for _validate_email_config function."""

    def test_no_email_key(self):
        """Config without email key returns None."""
        self.assertIsNone(_validate_email_config({}))

    def test_email_not_dict(self):
        """Config with non-dict email value returns None."""
        self.assertIsNone(_validate_email_config({"email": "not a dict"}))

    def test_missing_required_field(self):
        """Config missing smtp_host returns None."""
        config = {"email": {"smtp_port": 25, "sender": "a@b.com", "recipients": ["c@d.com"]}}
        self.assertIsNone(_validate_email_config(config))

    def test_empty_recipients_list(self):
        """Config with empty recipients list returns None."""
        config = {"email": {
            "smtp_host": "mail.example.com",
            "smtp_port": 25,
            "sender": "a@b.com",
            "recipients": [],
        }}
        self.assertIsNone(_validate_email_config(config))

    def test_recipients_not_list(self):
        """Config with recipients as string returns None."""
        config = {"email": {
            "smtp_host": "mail.example.com",
            "smtp_port": 25,
            "sender": "a@b.com",
            "recipients": "c@d.com",
        }}
        self.assertIsNone(_validate_email_config(config))

    def test_valid_config(self):
        """Complete config returns email settings dict."""
        config = {"email": {
            "smtp_host": "mail.example.com",
            "smtp_port": 587,
            "sender": "pipeline@example.com",
            "recipients": ["admin@example.com"],
        }}
        result = _validate_email_config(config)
        self.assertIsNotNone(result)
        self.assertEqual(result["smtp_host"], "mail.example.com")


class TestSendErrorNotification(unittest.TestCase):
    """Tests for send_error_notification function."""

    def _valid_config(self):
        return {"email": {
            "smtp_host": "mail.example.com",
            "smtp_port": 587,
            "sender": "pipeline@example.com",
            "recipients": ["admin@example.com"],
        }}

    def test_no_email_config_returns_false(self):
        """No email config means no notification, returns False."""
        result = send_error_notification("test.csv", "bad data", {})
        self.assertFalse(result)

    def test_incomplete_config_returns_false(self):
        """Incomplete email config returns False without error."""
        config = {"email": {"smtp_host": "mail.example.com"}}
        result = send_error_notification("test.csv", "bad data", config)
        self.assertFalse(result)

    @patch("processor.notifier.smtplib.SMTP")
    def test_successful_send(self, mock_smtp_class):
        """Email is sent successfully with valid config."""
        mock_server = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        config = self._valid_config()
        result = send_error_notification("expenses.csv", "Missing columns", config)
        self.assertTrue(result)
        mock_server.sendmail.assert_called_once()

    @patch("processor.notifier.smtplib.SMTP")
    def test_smtp_failure_returns_false(self, mock_smtp_class):
        """SMTP connection failure returns False without raising."""
        mock_smtp_class.side_effect = ConnectionRefusedError("Connection refused")

        config = self._valid_config()
        result = send_error_notification("expenses.csv", "Missing columns", config)
        self.assertFalse(result)

    @patch("processor.notifier.smtplib.SMTP")
    def test_email_contains_filename_and_reason(self, mock_smtp_class):
        """Sent email contains the filename and failure reason."""
        mock_server = MagicMock()
        mock_smtp_class.return_value.__enter__ = MagicMock(return_value=mock_server)
        mock_smtp_class.return_value.__exit__ = MagicMock(return_value=False)

        config = self._valid_config()
        send_error_notification("bad_file.csv", "Row 2 has 3 columns", config)

        call_args = mock_server.sendmail.call_args
        message_body = call_args[0][2]
        self.assertIn("bad_file.csv", message_body)
        self.assertIn("Row 2 has 3 columns", message_body)


if __name__ == "__main__":
    unittest.main()
