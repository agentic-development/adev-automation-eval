"""Email notification module.

Sends email alerts when CSV files fail validation. Configuration is read
from config.json. If config is missing or incomplete, notifications are
silently skipped. SMTP failures never crash the pipeline.
"""

import json
import smtplib
import sys
from email.mime.text import MIMEText
from pathlib import Path


def load_config(config_path="config.json"):
    """Load configuration from a JSON file.

    Args:
        config_path: Path to the config file (default: config.json).

    Returns:
        dict with configuration, or empty dict if file is missing or invalid.
    """
    try:
        path = Path(config_path)
        if not path.exists():
            return {}
        content = path.read_text()
        return json.loads(content)
    except (json.JSONDecodeError, OSError) as e:
        print(f"Warning: Could not read config file: {e}", file=sys.stderr)
        return {}


def _validate_email_config(config):
    """Check that the email configuration has all required fields.

    Args:
        config: dict with the full configuration.

    Returns:
        dict with email settings if valid, or None if incomplete.
    """
    email_cfg = config.get("email")
    if not email_cfg or not isinstance(email_cfg, dict):
        return None

    required = ("smtp_host", "smtp_port", "sender", "recipients")
    for field in required:
        if field not in email_cfg or not email_cfg[field]:
            return None

    # recipients must be a non-empty list
    recipients = email_cfg["recipients"]
    if not isinstance(recipients, list) or len(recipients) == 0:
        return None

    return email_cfg


def send_error_notification(filename, reason, config):
    """Send an email notification about a CSV validation failure.

    Args:
        filename: Name of the CSV file that failed.
        reason: String describing the failure reason.
        config: dict with full configuration (must have 'email' key).

    Returns:
        True if email was sent, False otherwise.
    """
    email_cfg = _validate_email_config(config)
    if email_cfg is None:
        return False

    subject = f"CSV Processing Error: {filename}"
    body = (
        f"File: {filename}\n"
        f"Status: FAILED\n"
        f"Reason: {reason}\n"
        f"\nThis is an automated notification from the CSV processing pipeline."
    )

    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = email_cfg["sender"]
    msg["To"] = ", ".join(email_cfg["recipients"])

    try:
        smtp_host = email_cfg["smtp_host"]
        smtp_port = int(email_cfg["smtp_port"])

        with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
            # Optional authentication
            username = email_cfg.get("username")
            password = email_cfg.get("password")
            if username and password:
                server.starttls()
                server.login(username, password)

            server.sendmail(
                email_cfg["sender"],
                email_cfg["recipients"],
                msg.as_string(),
            )
        return True
    except Exception as e:
        print(f"Warning: Failed to send email notification: {e}", file=sys.stderr)
        return False
